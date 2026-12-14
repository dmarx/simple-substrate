//! Restricted single-writer feasibility probe. Default graph, deterministic
//! ASK queries only. Existing Oxigraph query engine and storage, actual Salsa
//! memoization. No arbitrary-query dependency claim, no candidate transactions.
use oxigraph::store::Store;
use oxrdf::{GraphName, NamedNode, NamedOrBlankNode, Quad, Term};
use salsa::Setter;
use spareval::{InternalQuad, QueryEvaluator, QueryResults, QueryableDataset};
use spargebra::SparqlParser;
use std::convert::Infallible;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::sync::{Arc, atomic::{AtomicUsize, Ordering}};

const BUCKETS: usize = 8192;
type Pattern = [Option<Term>; 3];

fn bucket(pattern: &Pattern) -> usize {
    let mut hash = DefaultHasher::new();
    pattern.hash(&mut hash);
    hash.finish() as usize % BUCKETS
}

#[salsa::input]
struct Epoch {
    #[returns(copy)]
    generation: u64,
}

#[salsa::input]
struct Inquiry {
    #[returns(ref)]
    text: String,
}

#[salsa::db]
trait Db: salsa::Database {
    fn store(&self) -> &Store;
    fn epochs(&self) -> &[Epoch];
    fn executions(&self) -> &AtomicUsize;
}

#[salsa::db]
#[derive(Clone)]
struct Database {
    storage: salsa::Storage<Self>,
    store: Store,
    epochs: Arc<Vec<Epoch>>,
    executions: Arc<AtomicUsize>,
}

#[salsa::db]
impl salsa::Database for Database {}

#[salsa::db]
impl Db for Database {
    fn store(&self) -> &Store { &self.store }
    fn epochs(&self) -> &[Epoch] { &self.epochs }
    fn executions(&self) -> &AtomicUsize { &self.executions }
}

impl Database {
    fn new() -> Self {
        let mut db = Self {
            storage: salsa::Storage::default(),
            store: Store::new().unwrap(),
            epochs: Arc::new(Vec::new()),
            executions: Arc::new(AtomicUsize::new(0)),
        };
        db.epochs = Arc::new((0..BUCKETS).map(|_| Epoch::new(&db, 0)).collect());
        db
    }
    fn mutate(&mut self, q: &Quad, insert: bool) {
        assert_eq!(q.graph_name, GraphName::DefaultGraph);
        // No reads between store mutation and epoch updates; no concurrent DB
        // clones/queries are exposed by this private test harness.
        let present = self.store.contains(q).unwrap();
        if present == insert { return; }
        if insert { self.store.insert(q).unwrap(); }
        else { self.store.remove(q).unwrap(); }
        let terms: [Term;3] = [q.subject.clone().into(),q.predicate.clone().into(),q.object.clone()];
        let mut touched = std::collections::BTreeSet::new();
        // All bound/unbound patterns a changed triple could match. Hash
        // collisions are conservative over-invalidation, never missed reads.
        for mask in 0..8 {
            let pattern = std::array::from_fn(|i| if mask & (1<<i) != 0 {
                Some(terms[i].clone())
            } else { None });
            touched.insert(bucket(&pattern));
        }
        for i in touched {
            let epoch = self.epochs[i];
            let value = epoch.generation(self);
            epoch.set_generation(self).to(value+1);
        }
    }
}

struct TrackedDataset<'a> { db: &'a dyn Db }

impl<'a> QueryableDataset<'a> for TrackedDataset<'a> {
    type InternalTerm = Term;
    type Error = Infallible;

    fn internal_quads_for_pattern(
        &self, s: Option<&Term>, p: Option<&Term>, o: Option<&Term>,
        graph: Option<Option<&Term>>,
    ) -> impl Iterator<Item=Result<InternalQuad<Term>,Infallible>> + use<'a> {
        // Named graphs are outside this experiment and cannot be inserted.
        if graph != Some(None) {
            return Vec::new().into_iter();
        }
        let pattern = [s.cloned(),p.cloned(),o.cloned()];
        let _generation = self.db.epochs()[bucket(&pattern)].generation(self.db);
        // Track the pattern BEFORE accessing storage, even when no match.
        let subject = match s.map(|v| NamedOrBlankNode::try_from(v.clone())) {
            Some(Ok(v)) => Some(v),
            Some(Err(_)) => return Vec::new().into_iter(),
            None => None,
        };
        let predicate = match p.map(|v| NamedNode::try_from(v.clone())) {
            Some(Ok(v)) => Some(v),
            Some(Err(_)) => return Vec::new().into_iter(),
            None => None,
        };
        // Eagerly collect each pattern for this small probe. A production
        // adapter needs streaming/error propagation and pinned snapshots.
        self.db.store().quads_for_pattern(
            subject.as_ref().map(|s| s.as_ref()),
            predicate.as_ref().map(|p| p.as_ref()),
            o.map(|o| o.as_ref()),
            Some(GraphName::DefaultGraph.as_ref()),
        ).map(|q| {
            let q = q.unwrap();
            Ok(InternalQuad {
                subject:q.subject.into(),predicate:q.predicate.into(),
                object:q.object,graph_name:None,
            })
        }).collect::<Vec<_>>().into_iter()
    }
    fn internalize_term(&self, term:Term)->Result<Term,Infallible> { Ok(term) }
    fn externalize_term(&self, term:Term)->Result<Term,Infallible> { Ok(term) }
}

#[salsa::tracked(returns(copy))]
fn answer(db:&dyn Db, inquiry:Inquiry)->bool {
    db.executions().fetch_add(1,Ordering::SeqCst);
    let query=SparqlParser::new().parse_query(inquiry.text(db)).unwrap();
    match QueryEvaluator::new().prepare(&query).execute(TrackedDataset{db}).unwrap() {
        QueryResults::Boolean(b)=>b,
        _=>panic!("ASK only"),
    }
}

// A downstream computation, allowing Salsa red/green reuse to be observed.
#[salsa::tracked(returns(copy))]
fn combined(db:&dyn Db, pair:InquiryPair)->bool {
    answer(db,pair.left(db)) && answer(db,pair.right(db))
}

#[salsa::input]
struct InquiryPair {
    #[returns(copy)]
    left:Inquiry,
    #[returns(copy)]
    right:Inquiry,
}

#[cfg(test)]
mod tests {
    use super::*;
    fn node(s:&str)->NamedNode { NamedNode::new(format!("https://example.invalid/{s}")).unwrap() }
    fn edge(s:&str,p:&str,o:&str)->Quad {
        Quad::new(node(s),node(p),node(o),GraphName::DefaultGraph)
    }
    fn ask(db:&Database,text:&str)->Inquiry {
        Inquiry::new(db,format!("PREFIX ex: <https://example.invalid/> ASK {{ {text} }}"))
    }
    fn fresh(db:&Database,q:Inquiry)->bool {
        #[allow(deprecated)]
        match db.store.query(q.text(db).as_str()).unwrap() {
            oxigraph::sparql::QueryResults::Boolean(v)=>v,
            _=>panic!("ASK only"),
        }
    }
    fn check(db:&Database,q:Inquiry,expected:bool) {
        assert_eq!(answer(db,q),expected);
        assert_eq!(fresh(db,q),expected);
    }

    #[test]
    fn empty_reads_insert_delete_and_unrelated_reuse() {
        let mut db=Database::new();
        let a=ask(&db,"ex:a ex:support ex:e");
        let b=ask(&db,"ex:b ex:support ex:f");
        check(&db,a,false);
        check(&db,b,false);
        assert_eq!(db.executions.load(Ordering::SeqCst),2);
        check(&db,a,false);
        check(&db,b,false);
        assert_eq!(db.executions.load(Ordering::SeqCst),2);
        db.mutate(&edge("a","support","e"),true);
        check(&db,a,true);
        check(&db,b,false);
        assert_eq!(db.executions.load(Ordering::SeqCst),3);
        db.mutate(&edge("a","support","e"),false);
        check(&db,a,false);
        check(&db,b,false);
        assert_eq!(db.executions.load(Ordering::SeqCst),4);
    }

    #[test]
    fn negation_recursive_paths_and_changed_target_domain() {
        let mut db=Database::new();
        let gap=ask(&db,"ex:a ex:type ex:Claim FILTER NOT EXISTS { ex:a ex:support ?e . ?e ex:active ex:yes }");
        let reach=ask(&db,"ex:a ex:depends+ ex:z");
        let domain=ask(&db,"?c ex:type ex:Claim");
        let steps=[
            (edge("a","type","Claim"),true,(true,false,true)),
            (edge("a","support","e"),true,(true,false,true)),
            (edge("e","active","yes"),true,(false,false,true)),
            (edge("a","depends","b"),true,(false,false,true)),
            (edge("b","depends","z"),true,(false,true,true)),
            (edge("b","depends","a"),true,(false,true,true)),
            (edge("b","depends","z"),false,(false,false,true)),
            (edge("e","active","yes"),false,(true,false,true)),
            (edge("a","type","Claim"),false,(false,false,false)),
        ];
        check(&db,gap,false);
        check(&db,reach,false);
        check(&db,domain,false);
        for (q,insert,(g,r,d)) in steps {
            db.mutate(&q,insert);
            check(&db,gap,g);
            check(&db,reach,r);
            check(&db,domain,d);
        }
    }

    #[test]
    fn shared_intermediate_and_unchanged_answer() {
        let mut db=Database::new();
        let a=ask(&db,"ex:a ex:support ?e");
        let b=ask(&db,"ex:b ex:support ?e");
        db.mutate(&edge("a","support","e"),true);
        db.mutate(&edge("b","support","f"),true);
        let pair=InquiryPair::new(&db,a,b);
        assert!(combined(&db,pair));
        assert_eq!(db.executions.load(Ordering::SeqCst),2);
        db.mutate(&edge("a","support","g"),true);
        assert!(combined(&db,pair));
        // a may have rerun, but b is reused, and a's result is unchanged.
        assert_eq!(db.executions.load(Ordering::SeqCst),3);
        check(&db,a,true);
        check(&db,b,true);
        assert_eq!(db.executions.load(Ordering::SeqCst),3);
    }
}
