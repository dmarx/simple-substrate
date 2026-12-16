//! Restricted single-writer feasibility probe. Deterministic local ASK and
//! SELECT queries on default/named graphs. Existing Oxigraph query engine and storage, actual Salsa
//! memoization. No arbitrary-query dependency claim, no candidate transactions.
use oxigraph::store::Store;
use oxrdf::{GraphName, NamedNode, NamedOrBlankNode, Quad, Term};
use salsa::Setter;
use spareval::{InternalQuad, QueryEvaluator, QueryResults, QueryableDataset};
use spargebra::SparqlParser;
use std::convert::Infallible;
use std::cell::RefCell;
use std::collections::{BTreeSet, HashMap};
use std::sync::Mutex;

mod reverse;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::sync::{Arc, atomic::{AtomicUsize, Ordering}};

const BUCKETS: usize = 8192;
#[derive(Clone, Debug, Hash, Eq, PartialEq)]
enum Scope { Default, Named(Term), AnyNamed }
type Pattern = ([Option<Term>; 3], Scope);

fn bucket(pattern: &Pattern, size: usize) -> usize {
    let mut hash = DefaultHasher::new();
    pattern.hash(&mut hash);
    hash.finish() as usize % size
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
    fn catalog(&self) -> Epoch;
    fn observations(&self) -> &Mutex<HashMap<Inquiry,BTreeSet<usize>>>;
}

#[salsa::db]
#[derive(Clone)]
struct Database {
    storage: salsa::Storage<Self>,
    store: Store,
    epochs: Arc<Vec<Epoch>>,
    executions: Arc<AtomicUsize>,
    catalog: Option<Epoch>,
    observations: Arc<Mutex<HashMap<Inquiry,BTreeSet<usize>>>>,
}

#[salsa::db]
impl salsa::Database for Database {}

#[salsa::db]
impl Db for Database {
    fn store(&self) -> &Store { &self.store }
    fn epochs(&self) -> &[Epoch] { &self.epochs }
    fn executions(&self) -> &AtomicUsize { &self.executions }
    fn catalog(&self) -> Epoch { self.catalog.unwrap() }
    fn observations(&self) -> &Mutex<HashMap<Inquiry,BTreeSet<usize>>> { &self.observations }
}

impl Database {
    fn new() -> Self { Self::with_buckets(BUCKETS) }
    fn with_buckets(size: usize) -> Self {
        assert!(size > 0);
        let mut db = Self {
            storage: salsa::Storage::default(),
            store: Store::new().unwrap(),
            epochs: Arc::new(Vec::new()),
            executions: Arc::new(AtomicUsize::new(0)),
            catalog: None,
            observations: Arc::new(Mutex::new(HashMap::new())),
        };
        db.epochs = Arc::new((0..size).map(|_| Epoch::new(&db, 0)).collect());
        db.catalog = Some(Epoch::new(&db, 0));
        db
    }
    fn bump(&mut self, epoch: Epoch) {
        let value=epoch.generation(self);
        epoch.set_generation(self).to(value.checked_add(1).unwrap());
    }

    fn invalidate(&mut self, quads: impl IntoIterator<Item=Quad>) -> BTreeSet<usize> {
        let mut touched=std::collections::BTreeSet::new();
        for q in quads {
            let terms: [Term;3]=[q.subject.into(),q.predicate.into(),q.object];
            let scopes=match q.graph_name {
                GraphName::DefaultGraph=>vec![Scope::Default],
                GraphName::NamedNode(n)=>vec![Scope::Named(n.into()),Scope::AnyNamed],
                GraphName::BlankNode(n)=>vec![Scope::Named(n.into()),Scope::AnyNamed],
            };
            for mask in 0..8 {
                let pattern=std::array::from_fn(|i| if mask & (1<<i)!=0 {
                    Some(terms[i].clone())
                } else { None });
                for scope in &scopes {
                    touched.insert(bucket(&(pattern.clone(),scope.clone()),self.epochs.len()));
                }
            }
        }
        for &i in &touched { self.bump(self.epochs[i]); }
        touched
    }

    fn mutate(&mut self,q:&Quad,insert:bool) -> BTreeSet<usize> {
        // Private sequential harness: no observations between the store
        // commit and epoch publication. No shared mutable DB exposed.
        let present=self.store.contains(q).unwrap();
        if present==insert { return BTreeSet::new(); }
        let name=match &q.graph_name {
            GraphName::DefaultGraph=>None,
            GraphName::NamedNode(n)=>Some(NamedOrBlankNode::from(n.clone())),
            GraphName::BlankNode(n)=>Some(NamedOrBlankNode::from(n.clone())),
        };
        let new_graph=insert && name.as_ref().is_some_and(|n|
            !self.store.contains_named_graph(n).unwrap());
        if insert { self.store.insert(q).unwrap(); }
        else { self.store.remove(q).unwrap(); }
        let mut touched=self.invalidate([q.clone()]);
        if new_graph { self.bump(self.catalog()); touched.insert(self.epochs.len()); }
        touched
    }

    fn create_graph(&mut self,name:&NamedOrBlankNode) -> BTreeSet<usize> {
        if !self.store.contains_named_graph(name).unwrap() {
            self.store.insert_named_graph(name).unwrap();
            self.bump(self.catalog());
            return BTreeSet::from([self.epochs.len()]);
        }
        BTreeSet::new()
    }

    fn drop_graph(&mut self,name:&NamedOrBlankNode) -> BTreeSet<usize> {
        if self.store.contains_named_graph(name).unwrap() {
            let graph=GraphName::from(name.clone());
            let removed=self.store.quads_for_pattern(None,None,None,Some(graph.as_ref()))
                .collect::<Result<Vec<_>,_>>().unwrap();
            self.store.remove_named_graph(name).unwrap();
            let mut touched=self.invalidate(removed);
            self.bump(self.catalog());
            touched.insert(self.epochs.len());
            return touched;
        }
        BTreeSet::new()
    }

}

struct TrackedDataset<'a> { db: &'a dyn Db, reads: &'a RefCell<BTreeSet<usize>> }

impl<'a> QueryableDataset<'a> for TrackedDataset<'a> {
    type InternalTerm = Term;
    type Error = Infallible;

    fn internal_quads_for_pattern(
        &self, s: Option<&Term>, p: Option<&Term>, o: Option<&Term>,
        graph: Option<Option<&Term>>,
    ) -> impl Iterator<Item=Result<InternalQuad<Term>,Infallible>> + use<'a> {
        let scope=match graph {
            Some(None)=>Scope::Default,
            Some(Some(g))=>Scope::Named(g.clone()),
            None=>Scope::AnyNamed,
        };
        let pattern=([s.cloned(),p.cloned(),o.cloned()],scope.clone());
        let key=bucket(&pattern,self.db.epochs().len());
        self.reads.borrow_mut().insert(key);
        let _generation=self.db.epochs()[key].generation(self.db);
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
        let graph_name=match &scope {
            Scope::Default=>Some(GraphName::DefaultGraph),
            Scope::AnyNamed=>None,
            Scope::Named(term)=>match NamedOrBlankNode::try_from(term.clone()) {
                Ok(n)=>Some(GraphName::from(n)),
                Err(_)=>return Vec::new().into_iter(),
            },
        };
        // Eagerly collect each pattern for this small probe. A production
        // adapter needs streaming/error propagation and pinned snapshots.
        self.db.store().quads_for_pattern(
            subject.as_ref().map(|s| s.as_ref()),
            predicate.as_ref().map(|p| p.as_ref()),
            o.map(|o| o.as_ref()),
            graph_name.as_ref().map(|g| g.as_ref()),
        ).map(|q| q.unwrap()).filter(|q| scope != Scope::AnyNamed || q.graph_name != GraphName::DefaultGraph).map(|q| {
            Ok(InternalQuad {
                subject:q.subject.into(),predicate:q.predicate.into(),
                object:q.object,graph_name:match q.graph_name {
                    GraphName::DefaultGraph=>None,
                    GraphName::NamedNode(n)=>Some(n.into()),
                    GraphName::BlankNode(n)=>Some(n.into()),
                },
            })
        }).collect::<Vec<_>>().into_iter()
    }
    fn internal_named_graphs(&self)->impl Iterator<Item=Result<Term,Infallible>>+use<'a> {
        self.reads.borrow_mut().insert(self.db.epochs().len());
        let _generation=self.db.catalog().generation(self.db);
        self.db.store().named_graphs().map(|g| Ok(g.unwrap().into()))
            .collect::<Vec<_>>().into_iter()
    }
    fn contains_internal_graph_name(&self,name:&Term)->Result<bool,Infallible> {
        self.reads.borrow_mut().insert(self.db.epochs().len());
        let _generation=self.db.catalog().generation(self.db);
        Ok(NamedOrBlankNode::try_from(name.clone()).is_ok_and(|n|
            self.db.store().contains_named_graph(&n).unwrap()))
    }
    fn internalize_term(&self, term:Term)->Result<Term,Infallible> { Ok(term) }
    fn externalize_term(&self, term:Term)->Result<Term,Infallible> { Ok(term) }
}

#[salsa::tracked(returns(copy))]
fn answer(db:&dyn Db, inquiry:Inquiry)->bool {
    db.executions().fetch_add(1,Ordering::SeqCst);
    let query=SparqlParser::new().parse_query(inquiry.text(db)).unwrap();
    let reads=RefCell::new(BTreeSet::new());
    let value=match QueryEvaluator::new().prepare(&query).execute(TrackedDataset{db,reads:&reads}).unwrap() {
        QueryResults::Boolean(b)=>b,
        _=>panic!("ASK only"),
    };
    db.observations().lock().unwrap().insert(inquiry,reads.into_inner());
    value
}

// Complete result consumption. Preserve column names, unbound cells and
// multiplicities. Normalize ONLY unordered bags, not ordered sequences.
// Terms are serialized with Oxigraph's RDF term Display (including datatype,
// language and blank-node identity) for this bounded in-process comparison.
type Rows=(Vec<String>,Vec<Vec<Option<String>>>);

fn collect_rows(results:QueryResults<'_>,ordered:bool)->Rows {
    let QueryResults::Solutions(solutions)=results else { panic!("SELECT only"); };
    let vars=solutions.variables().iter().map(|v|v.as_str().to_owned()).collect::<Vec<_>>();
    let mut rows=solutions.map(|row| {
        let row=row.unwrap();
        vars.iter().map(|v|row.get(v.as_str()).map(ToString::to_string)).collect::<Vec<_>>()
    }).collect::<Vec<_>>();
    if !ordered { rows.sort(); }
    (vars,rows)
}

#[salsa::tracked]
fn select(db:&dyn Db,inquiry:Inquiry)->Rows {
    db.executions().fetch_add(1,Ordering::SeqCst);
    let query=SparqlParser::new().parse_query(inquiry.text(db)).unwrap();
    let reads=RefCell::new(BTreeSet::new());
    let value=collect_rows(QueryEvaluator::new().prepare(&query).execute(TrackedDataset{db,reads:&reads}).unwrap(),false);
    db.observations().lock().unwrap().insert(inquiry,reads.into_inner());
    value
}

#[salsa::tracked]
fn select_ordered(db:&dyn Db,inquiry:Inquiry)->Rows {
    db.executions().fetch_add(1,Ordering::SeqCst);
    let query=SparqlParser::new().parse_query(inquiry.text(db)).unwrap();
    let reads=RefCell::new(BTreeSet::new());
    let value=collect_rows(QueryEvaluator::new().prepare(&query).execute(TrackedDataset{db,reads:&reads}).unwrap(),true);
    db.observations().lock().unwrap().insert(inquiry,reads.into_inner());
    value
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

    fn query(db:&Database,text:&str)->Inquiry {
        Inquiry::new(db,format!("PREFIX ex: <https://example.invalid/> {text}"))
    }

    fn check_select(db:&Database,q:Inquiry,ordered:bool) {
        #[allow(deprecated)]
        let expected=collect_rows(db.store.query(q.text(db).as_str()).unwrap(),ordered);
        assert_eq!(if ordered {select_ordered(db,q)} else {select(db,q)},&expected);
    }

    #[test]
    fn named_graph_catalog_and_scope() {
        let mut db=Database::new();
        let catalog=query(&db,"SELECT ?g WHERE { GRAPH ?g {} }");
        let named=query(&db,"SELECT ?g ?s WHERE { GRAPH ?g { ?s ex:p ex:o } }");
        let default=ask(&db,"ex:a ex:p ex:o");
        let missing=ask(&db,"GRAPH ex:g { ex:a ex:p ex:o }");
        let empty=ask(&db,"GRAPH ex:g {}");
        let g=NamedOrBlankNode::from(node("g"));
        let h=NamedOrBlankNode::from(node("h"));
        let q=Quad::new(node("a"),node("p"),node("o"),node("g"));
        check_select(&db,catalog,false); check_select(&db,named,false);
        check(&db,empty,false); check(&db,missing,false); check(&db,default,false);
        db.create_graph(&g);
        check_select(&db,catalog,false); assert_eq!(select(&db,catalog).1.len(),1);
        check(&db,empty,true); check(&db,missing,false);
        db.mutate(&q,true);
        check_select(&db,named,false); assert_eq!(select(&db,named).1.len(),1);
        check(&db,missing,true); check(&db,default,false);
        db.mutate(&edge("a","p","o"),true);
        check(&db,default,true); check_select(&db,named,false);
        db.mutate(&q,false);
        check(&db,empty,true); check(&db,missing,false);
        check_select(&db,named,false); assert!(select(&db,named).1.is_empty());
        db.create_graph(&h); db.mutate(&q,true);
        db.drop_graph(&g);
        check_select(&db,catalog,false); assert_eq!(select(&db,catalog).1.len(),1);
        check_select(&db,named,false); check(&db,empty,false);
        check(&db,missing,false); check(&db,default,true);
    }

    #[test]
    fn complete_select_bag_order_optional_and_aggregation() {
        let mut db=Database::new();
        let bag=query(&db,"SELECT ?s WHERE { ?s ex:p ?o }");
        let optional=query(&db,"SELECT ?s ?v WHERE { ?s ex:p ?o OPTIONAL { ?s ex:label ?v } }");
        let ordered=query(&db,"SELECT ?s ?o WHERE { ?s ex:p ?o } ORDER BY ?s ?o");
        let counts=query(&db,"SELECT ?s (COUNT(?o) AS ?n) WHERE { ?s ex:p ?o } GROUP BY ?s");
        for (q,insert) in [
            (edge("a","p","z"),true),(edge("a","p","b"),true),
            (edge("b","p","a"),true),(edge("a","label","v"),true),
            (edge("a","p","z"),false),(edge("a","label","v"),false),
        ] {
            db.mutate(&q,insert);
            for q in [bag,optional,counts] {check_select(&db,q,false);}
            check_select(&db,ordered,true);
        }
        assert_eq!(select(&db,bag).1.len(),2);
        assert!(select(&db,optional).1.iter().all(|r|r[1].is_none()));
        db.mutate(&edge("a","p","z"),true);
        check_select(&db,bag,false);
        assert_eq!(select(&db,bag).1.iter().filter(|r|r[0]==Some(node("a").to_string())).count(),2);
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
    // Explicitly opted-in scale test, separate from small semantic fixtures.
    // A domain SELECT is memoized; the driver visits every current subject.
    // Actual execution counts include domain and subject queries.
    #[test]
    #[ignore = "run the scale experiment explicitly in release mode"]
    fn scale_dynamic_domain() {
        use std::collections::{BTreeSet,HashMap};
        use std::time::Instant;
        let claims=40_000usize;
        let evidence=10_000usize;
        for buckets in [8192,131072] {
            let start=Instant::now();
            let mut db=Database::with_buckets(buckets);
            let mut quads=Vec::new();
            for i in 0..claims {
                let c=format!("c{i}");
                quads.push(edge(&c,"type","Claim"));
                quads.push(edge(&c,"type","ActiveClaim"));
                quads.push(edge(&c,"active","yes"));
                quads.push(edge(&c,"supports",&format!("e{}",i%evidence)));
            }
            for i in 0..evidence {
                let e=format!("e{i}");
                quads.push(edge(&e,"type","Evidence"));
                quads.push(edge(&e,"active","yes"));
                quads.push(edge(&format!("c{i}"),"supports",&format!("e{}",(i+1)%evidence)));
            }
            assert_eq!(quads.len(),190_000);
            db.store.extend(quads).unwrap();
            let load_ms=start.elapsed().as_secs_f64()*1000.0;
            let domain=query(&db,"SELECT ?c WHERE { ?c ex:type ex:ActiveClaim }");
            let full=query(&db,"SELECT ?c WHERE { ?c ex:type ex:ActiveClaim FILTER NOT EXISTS { ?c ex:supports ?e . ?e ex:type ex:Evidence ; ex:active ex:yes } }");
            let mut queries=HashMap::<String,Inquiry>::new();
            let mut samples=Vec::new();
            let mutations=[
                (edge("e0","active","yes"),false),
                (edge("e0","active","yes"),true),
                (edge("e1","active","yes"),false),
                (edge("e1","active","yes"),true),
                (edge("new","type","ActiveClaim"),true),
                (edge("new","type","ActiveClaim"),false),
            ];
            for step in 0..=mutations.len() {
                let write=Instant::now();
                if step>0 {
                    let (q,insert)=&mutations[step-1];
                    db.mutate(q,*insert);
                }
                let mutation_ms=write.elapsed().as_secs_f64()*1000.0;
                let before=db.executions.load(Ordering::SeqCst);
                let tick=Instant::now();
                let roots=select(&db,domain).1.iter().map(|r|r[0].clone().unwrap()).collect::<Vec<_>>();
                let mut found=BTreeSet::new();
                for root in &roots {
                    let id=*queries.entry(root.clone()).or_insert_with(||ask(&db,&format!(
                        "{root} ex:type ex:ActiveClaim FILTER NOT EXISTS {{ {root} ex:supports ?e . ?e ex:type ex:Evidence ; ex:active ex:yes }}")));
                    if answer(&db,id) {found.insert(root.clone());}
                }
                let tracked_ms=tick.elapsed().as_secs_f64()*1000.0;
                let executions=db.executions.load(Ordering::SeqCst)-before;
                let tick=Instant::now();
                #[allow(deprecated)]
                let fresh=collect_rows(db.store.query(full.text(&db).as_str()).unwrap(),false);
                let full_ms=tick.elapsed().as_secs_f64()*1000.0;
                let expected=fresh.1.into_iter().map(|r|r[0].clone().unwrap()).collect::<BTreeSet<_>>();
                assert_eq!(found,expected);
                match step {0|2|4|6=>assert!(found.is_empty()),1|3=>assert_eq!(found.len(),3),
                    5=>assert_eq!(found.len(),1),_=>unreachable!()}
                if step>0 { assert!(executions<claims/10,"unexpected broad invalidation"); }
                samples.push(format!("{{\"step\":{step},\"roots\":{},\"findings\":{},\"executions\":{executions},\"mutation_ms\":{mutation_ms:.6},\"tracked_ms\":{tracked_ms:.6},\"full_ms\":{full_ms:.6}}}",roots.len(),found.len()));
            }
            println!("TRACKED_SCALE {{\"nodes\":50000,\"edges\":50000,\"quads\":190000,\"buckets\":{buckets},\"load_ms\":{load_ms:.6},\"samples\":[{}]}}",samples.join(","));
        }
    }

}

#[cfg(test)]
mod inbox;
