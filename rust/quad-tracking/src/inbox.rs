//! Real declared inbox dependencies, projected from a pinned native snapshot.
//! Counterfactual readiness updates only: never authorizes or applies intents.
use super::*;
use std::collections::BTreeMap;
use std::time::Instant;

const PREFIX: &str = "https://example.invalid/inbox/";
fn node(s: &str) -> NamedNode {
    NamedNode::new(format!("{PREFIX}{s}")).unwrap()
}
fn edge(s: &str, p: &str, o: &str) -> Quad {
    Quad::new(node(s), node(p), node(o), GraphName::DefaultGraph)
}
type Set = BTreeSet<String>;
type Map = BTreeMap<String, Set>;

#[derive(Default)]
struct Input {
    deps: Map,
    pending: Set,
    committed: Set,
}
impl Input {
    fn parse(text: &str) -> Self {
        let mut r = Self::default();
        for line in text.lines() {
            let parts: Vec<_> = line.split('\t').collect();
            match parts.as_slice() {
                ["S", id] => { assert!(r.pending.insert(id.to_string())); r.deps.entry(id.to_string()).or_default(); }
                ["D", id, dep] => { assert!(r.pending.contains(*id)); assert!(r.deps.get_mut(*id).unwrap().insert(dep.to_string())); }
                ["C", id] => { assert!(r.committed.insert(id.to_string())); }
                _ => panic!("bad projection row: {line}"),
            }
        }
        r
    }
    fn ready(&self, id: &str) -> bool {
        self.pending.contains(id) && self.deps[id].is_subset(&self.committed)
    }
    fn fresh(&self) -> Set {
        self.pending.iter().filter(|id| self.ready(id)).cloned().collect()
    }
}
struct Probe {
    input: Input,
    db: Database,
    queries: BTreeMap<String, Inquiry>,
    reverse: Map,
    indexed: Set,
    checks: usize,
    visits: usize,
    executions: usize,
    direct_ms: f64,
    tracked_ms: f64,
    fresh_ms: f64,
    stages: usize,
}
impl Probe {
    fn new(input: Input) -> Self {
        let mut db = Database::with_buckets(131072);
        let mut reverse = Map::new();
        let mut quads = Vec::new();
        for (id, ds) in &input.deps {
            if input.pending.contains(id) { quads.push(edge(id, "pending", "yes")); }
            for dep in ds {
                quads.push(edge(id, "depends", dep));
                reverse.entry(dep.clone()).or_default().insert(id.clone());
            }
        }
        for id in &input.committed { quads.push(edge(id, "committed", "yes")); }
        db.store.extend(quads).unwrap(); // before any memo exists
        let queries = input.deps.keys().map(|id| {
            let text = format!("PREFIX ex: <{PREFIX}> ASK {{ ex:{id} ex:pending ex:yes . FILTER NOT EXISTS {{ ex:{id} ex:depends ?d . FILTER NOT EXISTS {{ ?d ex:committed ex:yes }} }} }}");
            (id.clone(), Inquiry::new(&db, text))
        }).collect();
        let tick = Instant::now();
        let indexed = input.fresh();
        let direct_ms = tick.elapsed().as_secs_f64()*1000.;
        let checks = input.pending.len();
        Self { input, db, queries, reverse, indexed, checks, visits:0, executions:0,
               direct_ms, tracked_ms:0., fresh_ms:0., stages:0 }
    }
    fn update_index(&mut self, affected: Set) {
        let tick = Instant::now();
        self.checks += affected.len();
        for id in affected {
            if self.input.ready(&id) { self.indexed.insert(id); }
            else { self.indexed.remove(&id); }
        }
        self.direct_ms += tick.elapsed().as_secs_f64()*1000.;
    }
    fn pending(&mut self, id: &str, present: bool) {
        if present { self.input.pending.insert(id.into()); }
        else { self.input.pending.remove(id); }
        self.db.mutate(&edge(id, "pending", "yes"), present);
        self.update_index(Set::from([id.into()]));
    }
    fn committed(&mut self, id: &str, present: bool) {
        if present { self.input.committed.insert(id.into()); }
        else { self.input.committed.remove(id); }
        self.db.mutate(&edge(id, "committed", "yes"), present);
        self.update_index(self.reverse.get(id).cloned().unwrap_or_default());
    }
    fn compare(&mut self) {
        let tick = Instant::now();
        let expected = self.input.fresh();
        self.fresh_ms += tick.elapsed().as_secs_f64()*1000.;
        let before = self.db.executions.load(Ordering::SeqCst);
        let tick = Instant::now();
        // Visit all pending roots in this arm; do not hide root traversal cost.
        let tracked: Set = self.input.pending.iter()
            .filter(|id| answer(&self.db, self.queries[*id]))
            .cloned().collect();
        self.tracked_ms += tick.elapsed().as_secs_f64()*1000.;
        self.visits += self.input.pending.len();
        self.executions += self.db.executions.load(Ordering::SeqCst)-before;
        assert_eq!(self.indexed, expected);
        assert_eq!(tracked, expected);
        let q = format!("PREFIX ex: <{PREFIX}> SELECT ?s WHERE {{ ?s ex:pending ex:yes . FILTER NOT EXISTS {{ ?s ex:depends ?d . FILTER NOT EXISTS {{ ?d ex:committed ex:yes }} }} }}");
        #[allow(deprecated)]
        let rows = collect_rows(self.db.store.query(q.as_str()).unwrap(), false);
        let native: Set = rows.1.into_iter().map(|row| {
            let term = row[0].as_ref().unwrap();
            term.strip_prefix(&format!("<{PREFIX}")).unwrap().strip_suffix('>').unwrap().to_owned()
        }).collect();
        assert_eq!(native, expected, "fresh SPARQL differs from graph oracle");
        self.stages += 1;
    }
}
fn exercise(input: Input) {
    let n = input.pending.len();
    assert!(n>0);
    let edges: usize = input.deps.values().map(Set::len).sum();
    let mut p = Probe::new(input);
    p.compare();
    // Withdraw and reintroduce an actual submission. Then toggle one observed
    // prerequisite's membership as a disposable counterfactual, not a reorg.
    let first = p.input.pending.first().unwrap().clone();
    p.pending(&first, false); p.compare();
    p.pending(&first, true); p.compare();
    if let Some(dep) = p.reverse.keys().next().cloned() {
        let was = p.input.committed.contains(&dep);
        p.committed(&dep, !was); p.compare();
        p.committed(&dep, was); p.compare();
    }
    // Deterministic hypothetical order: readiness is NOT native eligibility.
    let mut simulated = 0;
    while let Some(id) = p.indexed.first().cloned() {
        p.pending(&id, false);
        p.committed(&id, true);
        p.compare();
        simulated += 1;
    }
    println!("INBOX_READINESS {{\"submissions\":{n},\"edges\":{edges},\"states\":{},\"hypothetical_commits\":{simulated},\"remaining\":{},\"direct_root_checks\":{},\"salsa_root_visits\":{},\"salsa_query_executions\":{},\"direct_ms\":{:.6},\"salsa_ms\":{:.6},\"fresh_graph_ms\":{:.6}}}",
        p.stages,p.input.pending.len(),p.checks,p.visits,p.executions,p.direct_ms,p.tracked_ms,p.fresh_ms);
}
#[test]
fn inbox_semantic_fixture() {
    exercise(Input::parse("S\ta\nS\tb\nS\tc\nD\tb\ta\nD\tc\tz\n"));
}
#[test]
#[ignore = "requires pinned actual workload exported by export_inbox.py"]
fn inbox_actual() {
    let path = std::env::var("SALSA_INBOX_TSV").expect("SALSA_INBOX_TSV");
    let input = Input::parse(&std::fs::read_to_string(path).unwrap());
    assert_eq!(input.pending.len(),54);
    exercise(input);
}
