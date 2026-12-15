//! Feasibility probe for a future binding, not a production dependency.
use oxigraph::io::{RdfFormat, RdfParser};
use oxigraph::model::Quad;
use oxigraph::sparql::{QueryResults, SparqlEvaluator};
use oxigraph::store::Store;
use serde_json::{Value, json};
use std::{collections::HashSet, error::Error, fs::{self,File}, path::Path, time::Instant};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

fn detach(results: QueryResults<'_>) -> Result<Value> {
    Ok(match results {
        QueryResults::Boolean(value) => json!({"kind":"ask","value":value}),
        QueryResults::Solutions(solutions) => {
            let variables: Vec<String> = solutions.variables().iter().map(|v|v.as_str().to_owned()).collect();
            let mut rows = Vec::<Vec<Option<String>>>::new();
            for row in solutions {
                let row=row?;
                rows.push(variables.iter().map(|v|row.get(v.as_str()).map(ToString::to_string)).collect());
            }
            rows.sort();
            json!({"kind":"select","variables":variables,"rows":rows})
        }
        QueryResults::Graph(triples) => {
            let mut rows=Vec::new();
            for t in triples {
                let t=t?;
                rows.push(vec![t.subject.to_string(),t.predicate.to_string(),t.object.to_string()]);
            }
            rows.sort();
            json!({"kind":"graph","rows":rows})
        }
    })
}

/// Proposed narrow native binding boundary: stage exact update, detach
/// query results, ask host for a decision, commit only on acceptance.
/// Rust lifetimes prevent returning a borrowed result iterator.
/// No user callback can receive a transaction or update the candidate.
fn checked_update(
    store: &Store, update: &str, queries: &[String],
    decide: impl FnOnce(&[Value]) -> Result<bool>,
) -> Result<(bool, Vec<Value>)> {
    let mut tx=store.start_transaction()?;
    SparqlEvaluator::new().parse_update(update)?.on_transaction(&mut tx).execute()?;
    let mut answers=Vec::new();
    for q in queries {
        answers.push(detach(SparqlEvaluator::new().parse_query(q)?.on_transaction(&tx).execute()?)?);
    }
    let accept=decide(&answers)?;
    if accept {tx.commit()?;} else {drop(tx);}
    Ok((accept,answers))
}

fn committed(store:&Store,queries:&[String])->Result<Vec<Value>> {
    queries.iter().map(|q|detach(SparqlEvaluator::new().parse_query(q)?.on_store(store).execute()?)).collect()
}

fn snapshot(store:&Store,path:&Path)->Result<()> {
    let expected=RdfParser::from_format(RdfFormat::NQuads).for_reader(File::open(path)?)
        .collect::<std::result::Result<HashSet<Quad>,_>>()?;
    let actual=store.quads_for_pattern(None,None,None,None)
        .collect::<std::result::Result<HashSet<Quad>,_>>()?;
    assert_eq!(actual,expected,"snapshot differs: {}",path.display());
    Ok(())
}

fn run(store:&Store,path:&Path)->Result<()> {
    let fixture:Value=serde_json::from_str(&fs::read_to_string(path.join("queries.json"))?)?;
    let queries:Vec<String>=serde_json::from_value(fixture["queries"].clone())?;
    let expected=|state:&str|->Vec<Value>{serde_json::from_value(fixture[state].clone()).unwrap()};
    let baseline=expected("baseline");
    let invalid=expected("invalid");
    let repaired=expected("repaired");
    let bad=fs::read_to_string(path.join("invalid.ru"))?;
    let good=fs::read_to_string(path.join("repair.ru"))?;
    let strict=|answers:&[Value]|->Result<bool>{
        Ok(answers[0]["rows"].as_array().unwrap().is_empty())
    };
    snapshot(store,&path.join("baseline.nq"))?;
    assert_eq!(committed(store,&queries)?,baseline);

    let start=Instant::now();
    let (accepted,answers)=checked_update(store,&bad,&queries,strict)?;
    assert!(!accepted);
    assert_eq!(answers,invalid);
    println!("CANDIDATE_VETO_MS {}",start.elapsed().as_secs_f64()*1000.);
    snapshot(store,&path.join("baseline.nq"))?;
    assert_eq!(committed(store,&queries)?,baseline);

    // A parse/evaluation failure or host decision error cannot publish.
    let mut broken=queries.clone();
    broken.push("not SPARQL".into());
    assert!(checked_update(store,&bad,&broken,|_|panic!("decision called after query failure")).is_err());
    snapshot(store,&path.join("baseline.nq"))?;
    assert!(checked_update(store,&bad,&queries,|_|Err(std::io::Error::other("decision failure").into())).is_err());
    snapshot(store,&path.join("baseline.nq"))?;

    // Advisory mode deliberately permits an invalid state.
    let (accepted,answers)=checked_update(store,&bad,&queries,|_|Ok(true))?;
    assert!(accepted);
    assert_eq!(answers,invalid);
    snapshot(store,&path.join("invalid.nq"))?;
    assert_eq!(committed(store,&queries)?,invalid);

    let (accepted,answers)=checked_update(store,&good,&queries,strict)?;
    assert!(accepted);
    assert_eq!(answers,repaired);
    snapshot(store,&path.join("repaired.nq"))?;
    assert_eq!(committed(store,&queries)?,repaired);
    println!("CANDIDATE_COMPLETE {{\"queries\":{},\"vetoes\":1,\"failed_decisions_or_queries\":2,\"commits\":2,\"mismatches\":0}}",queries.len());
    Ok(())
}

fn main()->Result<()> {
    let args:Vec<_>=std::env::args().collect();
    let path=Path::new(&args[1]);
    #[cfg(feature="disk")]
    if args.get(2).map(String::as_str)==Some("disk") {
        let store=Store::open(path.join("database"))?;
        run(&store,path)?;
        store.flush()?;
        drop(store);
        let reopened=Store::open(path.join("database"))?;
        snapshot(&reopened,&path.join("repaired.nq"))?;
        println!("CANDIDATE_DISK_REOPEN ok");
        return Ok(());
    }
    let store=Store::new()?;
    store.load_from_reader(RdfParser::from_format(RdfFormat::NQuads),File::open(path.join("baseline.nq"))?)?;
    run(&store,path)
}
