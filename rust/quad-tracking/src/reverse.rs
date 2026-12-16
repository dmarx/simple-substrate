//! Experimental reverse index over the *same* conservative dependency keys
//! Salsa reads. The index is derived, not authoritative. It indexes direct
//! registered query instances only; arbitrary downstream Salsa computations
//! are not scheduled here. Private sequential harness, immutable query inputs.
use super::*;
use std::collections::{BTreeMap, BTreeSet, HashMap};

#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd)]
enum Root { Domain, Subject(String) }

#[derive(Default)]
struct ReverseIndex {
    by_key: HashMap<usize,BTreeSet<Root>>,
    by_root: BTreeMap<Root,BTreeSet<usize>>,
}

impl ReverseIndex {
    fn remove(&mut self,root:&Root) {
        if let Some(keys)=self.by_root.remove(root) {
            for key in keys {
                let roots=self.by_key.get_mut(&key).unwrap();
                assert!(roots.remove(root));
                if roots.is_empty() {self.by_key.remove(&key);}
            }
        }
    }
    fn replace(&mut self,root:Root,keys:BTreeSet<usize>) {
        self.remove(&root);
        for &key in &keys {
            self.by_key.entry(key).or_default().insert(root.clone());
        }
        self.by_root.insert(root,keys);
    }
    fn refresh(&mut self,db:&Database,root:Root,id:Inquiry) {
        // Observation is published only after successful complete evaluation.
        // Cached direct results retain the previously registered read set.
        let observed=db.observations.lock().unwrap().remove(&id);
        if let Some(keys)=observed {
            self.replace(root,keys);
        } else {
            assert!(self.by_root.contains_key(&root),"unregistered cached result");
        }
    }
    fn affected(&self,changed:&BTreeSet<usize>)->BTreeSet<Root> {
        changed.iter().filter_map(|key|self.by_key.get(key))
            .flat_map(|roots|roots.iter().cloned()).collect()
    }
    fn memberships(&self)->usize {
        self.by_root.values().map(BTreeSet::len).sum()
    }
}

// An example dynamic query family, not an authoring DSL. Domain is a
// standard SELECT; check is a standard ASK template specialized per root.
// The index has no knowledge of support, evidence or claim semantics.
struct Maintained {
    domain:Inquiry,
    index:ReverseIndex,
    subjects:BTreeMap<String,Inquiry>,
    findings:BTreeSet<String>,
}

#[derive(Default,Debug)]
struct Work {
    subject_visits:usize,
    domain_visits:usize,
    domain_rows:usize,
    dirty_roots:usize,
}

fn check_query(db:&Database,root:&str)->Inquiry {
    Inquiry::new(db,format!(
        "PREFIX ex: <https://example.invalid/> ASK {{ {root} ex:type ex:ActiveClaim FILTER NOT EXISTS {{ {root} ex:supports ?e . ?e ex:type ex:Evidence ; ex:active ex:yes }} }}"))
}

impl Maintained {
    fn new(db:&Database)->(Self,Work) {
        let domain=Inquiry::new(db,"PREFIX ex: <https://example.invalid/> SELECT ?c WHERE { ?c ex:type ex:ActiveClaim }".into());
        let mut result=Self {domain,index:ReverseIndex::default(),subjects:BTreeMap::new(),findings:BTreeSet::new()};
        let work=result.update(db,BTreeSet::from([Root::Domain]));
        (result,work)
    }

    fn changed(&mut self,db:&Database,changed:&BTreeSet<usize>)->Work {
        let dirty=self.index.affected(changed);
        self.update(db,dirty)
    }

    fn update(&mut self,db:&Database,mut dirty:BTreeSet<Root>)->Work {
        let mut work=Work {dirty_roots:dirty.len(),..Work::default()};
        if dirty.remove(&Root::Domain) {
            work.domain_visits=1;
            let roots=select(db,self.domain).1.iter()
                .map(|r|r[0].clone().unwrap()).collect::<BTreeSet<_>>();
            work.domain_rows=roots.len();
            self.index.refresh(db,Root::Domain,self.domain);
            let removed=self.subjects.keys().filter(|r|!roots.contains(*r)).cloned().collect::<Vec<_>>();
            for root in removed {
                self.subjects.remove(&root);
                self.index.remove(&Root::Subject(root.clone()));
                self.findings.remove(&root);
                dirty.remove(&Root::Subject(root));
            }
            for root in roots {
                if !self.subjects.contains_key(&root) {
                    let id=check_query(db,&root);
                    self.subjects.insert(root.clone(),id);
                    dirty.insert(Root::Subject(root));
                }
            }
        }
        for root in dirty {
            let Root::Subject(root)=root else {unreachable!()};
            let Some(&id)=self.subjects.get(&root) else {continue};
            work.subject_visits+=1;
            if answer(db,id) {self.findings.insert(root.clone());}
            else {self.findings.remove(&root);}
            self.index.refresh(db,Root::Subject(root),id);
        }
        work
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::Instant;
    fn node(s:&str)->NamedNode {NamedNode::new(format!("https://example.invalid/{s}")).unwrap()}
    fn edge(s:&str,p:&str,o:&str)->Quad {Quad::new(node(s),node(p),node(o),GraphName::DefaultGraph)}
    fn key(s:&str)->String {node(s).to_string()}
    fn oracle(db:&Database)->BTreeSet<String> {
        #[allow(deprecated)]
        let result=db.store.query("PREFIX ex: <https://example.invalid/> SELECT ?c WHERE { ?c ex:type ex:ActiveClaim FILTER NOT EXISTS { ?c ex:supports ?e . ?e ex:type ex:Evidence ; ex:active ex:yes } }").unwrap();
        collect_rows(result,false).1.into_iter().map(|r|r[0].clone().unwrap()).collect()
    }
    fn assert_fresh(db:&Database,m:&Maintained,expected:&[&str]) {
        assert_eq!(m.findings,oracle(db));
        assert_eq!(m.findings,expected.iter().map(|s|key(s)).collect());
        assert_eq!(m.index.by_root.len(),m.subjects.len()+1);
    }

    #[test]
    fn reverse_index_replaces_and_unregisters() {
        let mut index=ReverseIndex::default();
        let a=Root::Subject("a".into());
        let b=Root::Subject("b".into());
        index.replace(a.clone(),BTreeSet::from([1,2]));
        index.replace(b.clone(),BTreeSet::from([2,3]));
        assert_eq!(index.affected(&BTreeSet::from([2])),BTreeSet::from([a.clone(),b.clone()]));
        index.replace(a.clone(),BTreeSet::from([4]));
        assert_eq!(index.affected(&BTreeSet::from([1,2])),BTreeSet::from([b.clone()]));
        index.remove(&b);
        assert!(index.affected(&BTreeSet::from([2,3])).is_empty());
        assert_eq!(index.memberships(),1);
    }

    #[test]
    fn reverse_dynamic_domain_negative_reads_and_reentry() {
        // Exercise both collisions and a large bucket registry. Deliberate
        // single-bucket collisions must over-invalidate, never miss changes.
        for buckets in [1,131072] {
            let mut db=Database::with_buckets(buckets);
            let (mut m,_)=Maintained::new(&db);
            for (q,insert,expected) in [
                (edge("a","type","ActiveClaim"),true,vec!["a"]),
                (edge("b","type","ActiveClaim"),true,vec!["a","b"]),
                (edge("a","supports","e"),true,vec!["a","b"]),
                (edge("e","type","Evidence"),true,vec!["a","b"]),
                (edge("e","active","yes"),true,vec!["b"]),
                (edge("a","supports","f"),true,vec!["b"]),
                (edge("f","type","Evidence"),true,vec!["b"]),
                (edge("f","active","yes"),true,vec!["b"]),
                (edge("a","supports","e"),false,vec!["b"]),
                (edge("e","active","yes"),false,vec!["b"]),
                (edge("f","active","yes"),false,vec!["a","b"]),
                (edge("a","type","ActiveClaim"),false,vec!["b"]),
                (edge("f","active","yes"),true,vec!["b"]),
                (edge("a","type","ActiveClaim"),true,vec!["b"]),
                (edge("f","active","yes"),false,vec!["a","b"]),
            ] {
                let touched=db.mutate(&q,insert);
                m.changed(&db,&touched);
                assert_fresh(&db,&m,&expected);
            }
            let touched=db.mutate(&edge("f","active","yes"),false);
            assert!(touched.is_empty());
            assert_eq!(m.changed(&db,&touched).subject_visits,0);
            assert_fresh(&db,&m,&["a","b"]);
        }
    }

    #[test]
    fn reverse_catalog_and_replaced_reads() {
        let mut db=Database::with_buckets(131072);
        let id=Inquiry::new(&db,"ASK { GRAPH <https://example.invalid/g> {} }".into());
        let root=Root::Subject("catalog".into());
        let mut index=ReverseIndex::default();
        assert!(!answer(&db,id));
        index.refresh(&db,root.clone(),id);
        let g=NamedOrBlankNode::from(node("g"));
        let changed=db.create_graph(&g);
        assert_eq!(index.affected(&changed),BTreeSet::from([root.clone()]));
        assert!(answer(&db,id));
        index.refresh(&db,root.clone(),id);
        let changed=db.drop_graph(&g);
        assert_eq!(index.affected(&changed),BTreeSet::from([root.clone()]));
        assert!(!answer(&db,id));
        index.refresh(&db,root,id);
    }

    #[test]
    #[ignore="run scale explicitly in release mode"]
    fn scale_reverse_index() {
        let claims=40_000usize;
        let evidence=10_000usize;
        let buckets=131072;
        let tick=Instant::now();
        let mut db=Database::with_buckets(buckets);
        let mut quads=Vec::new();
        for i in 0..claims {
            let c=format!("c{i}");
            quads.extend([edge(&c,"type","Claim"),edge(&c,"type","ActiveClaim"),
                          edge(&c,"active","yes"),edge(&c,"supports",&format!("e{}",i%evidence))]);
        }
        for i in 0..evidence {
            let e=format!("e{i}");
            quads.extend([edge(&e,"type","Evidence"),edge(&e,"active","yes"),
                          edge(&format!("c{i}"),"supports",&format!("e{}",(i+1)%evidence))]);
        }
        assert_eq!(quads.len(),190_000);
        db.store.extend(quads).unwrap();
        let load_ms=tick.elapsed().as_secs_f64()*1000.;
        let tick=Instant::now();
        let before=db.executions.load(Ordering::SeqCst);
        let (mut m,work)=Maintained::new(&db);
        let init_ms=tick.elapsed().as_secs_f64()*1000.;
        let initial_executions=db.executions.load(Ordering::SeqCst)-before;
        assert_eq!(work.subject_visits,claims);
        assert_eq!(m.findings,oracle(&db));
        assert!(m.findings.is_empty());
        println!("REVERSE_INIT {{\"nodes\":50000,\"edges\":50000,\"quads\":190000,\"buckets\":{buckets},\"load_ms\":{load_ms:.6},\"init_ms\":{init_ms:.6},\"executions\":{initial_executions},\"memberships\":{}}}",m.index.memberships());
        for (i,(q,insert,expected)) in [
            (edge("e0","active","yes"),false,3),
            (edge("e0","active","yes"),true,0),
            (edge("e1","active","yes"),false,3),
            (edge("e1","active","yes"),true,0),
            (edge("new","type","ActiveClaim"),true,1),
            (edge("new","type","ActiveClaim"),false,0),
        ].into_iter().enumerate() {
            let tick=Instant::now();
            let changed=db.mutate(&q,insert);
            let mutation_ms=tick.elapsed().as_secs_f64()*1000.;
            let before=db.executions.load(Ordering::SeqCst);
            let tick=Instant::now();
            let work=m.changed(&db,&changed);
            let incremental_ms=tick.elapsed().as_secs_f64()*1000.;
            let executions=db.executions.load(Ordering::SeqCst)-before;
            let tick=Instant::now();
            let fresh=oracle(&db);
            let full_ms=tick.elapsed().as_secs_f64()*1000.;
            assert_eq!(m.findings,fresh);
            assert_eq!(m.findings.len(),expected);
            assert!(work.subject_visits<claims/10);
            println!("REVERSE_STEP {{\"step\":{},\"roots\":{},\"findings\":{},\"executions\":{executions},\"subject_visits\":{},\"domain_visits\":{},\"domain_rows\":{},\"dirty_roots\":{},\"memberships\":{},\"mutation_ms\":{mutation_ms:.6},\"incremental_ms\":{incremental_ms:.6},\"full_ms\":{full_ms:.6}}}",i+1,m.subjects.len(),m.findings.len(),work.subject_visits,work.domain_visits,work.domain_rows,work.dirty_roots,m.index.memberships());
        }
    }
}
