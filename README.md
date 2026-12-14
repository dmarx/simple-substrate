# Simple Substrate

Clean-slate experiments toward a reusable, scalable graph and material substrate
for knowledge systems. This is **not** a port of Luria or experimental
luria-substrate. Neither reference implementation defines the new architecture.

Read [requirements and boundaries](docs/direction.md) and the
[first experiment](experiments/README.md).

## First executable experiment

Compare native Cypher evaluation in Neo4j, independent SHACL validation
(pySHACL), and a deliberately narrow local re-evaluation contract on the
same synthetic knowledge-shaped graph. No custom query language or general
incremental engine. The engine is an experimental dependency, not a selection.

Python 3.11+, Docker, a disposable local Neo4j database:

    docker compose up -d --wait
    python -m venv .venv
    . .venv/bin/activate
    pip install -r requirements-experiment.txt
    export SUBSTRATE_EXPERIMENT_URI=bolt://localhost:7687
    python -m unittest discover -s tests -p test_graph_validation.py -v
    python -m experiments.graph_validation --claims 40000 --evidence 10000 --edits 20

The benchmark destroys only nodes labeled SSPilot, in the explicitly
configured disposable database; do not point it at a real database.
Stop with `docker compose down -v`.

CI runs the small semantic tests and the 100K-element graph workload.
A million-element run can be selected by workflow dispatch. These workloads
are synthetic; actual Nucleation query/data evaluation is a separate gate.

## Embedded RDF and tracked query experiment

See [experiment 003](experiments/oxigraph.md). Install `requirements-rdf.txt` in a separate environment, then run:

    python -m unittest discover -s tests -p test_oxigraph_validation.py -v
    python -m experiments.oxigraph_validation --disk
    cargo test --manifest-path rust/quad-tracking/Cargo.toml
