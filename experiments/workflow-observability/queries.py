"""Configured project-local queries over structured event fields, not material prose.

This first cadence view deliberately requires one selected successful job per
PR and phase. A retry-rich dataset needs an explicit attempt selection rule.
"""
from luria_sdk.runtime import PREFIX, field

def f(name):
    return "<" + field(name) + ">"

EVENTS = PREFIX + (
    "SELECT ?id ?key ?kind ?pr ?phase ?start ?end ?created ?name ?outcome ?run ?job ?attempt WHERE { "
    '?id sf:scheme "WORKFLOW_EVENT" ; '
    + f("correlation") + " ?correlation ; "
    + f("event_key") + " ?key ; " + f("event_kind") + " ?kind ; "
    + f("pr_number") + " ?pr ; " + f("phase") + " ?phase ; "
    + f("occurred_epoch_s") + " ?start . "
    + " ".join("OPTIONAL { ?id " + f(key) + " ?" + var + " }" for key, var in (
        ("completed_epoch_s", "end"), ("provider_created_epoch_s", "created"),
        ("step_name", "name"), ("outcome", "outcome"), ("run_id", "run"),
        ("job_id", "job"), ("run_attempt", "attempt")))
    + " } ORDER BY ?start ?key"
)

CADENCE = PREFIX + (
    "SELECT ?pr ?opened ?verified ?merged ?authoritative ?pr_run ?main_run WHERE { "
    '?a sf:scheme "WORKFLOW_EVENT" ; ' + f("correlation") + ' ?correlation ; '
    + f("event_kind") + ' "pr-opened" ; ' + f("pr_number") + " ?pr ; " + f("occurred_epoch_s") + " ?opened . "
    + '?b sf:scheme "WORKFLOW_EVENT" ; ' + f("correlation") + ' ?correlation ; '
    + f("event_kind") + ' "pr-merged" ; ' + f("pr_number") + " ?pr ; " + f("occurred_epoch_s") + " ?merged . "
    + '?c sf:scheme "WORKFLOW_EVENT" ; ' + f("correlation") + ' ?correlation ; '
    + f("event_kind") + ' "job-execution" ; ' + f("pr_number") + " ?pr ; " + f("phase") + ' "pr" ; '
    + f("outcome") + ' "success" ; ' + f("completed_epoch_s") + " ?verified ; " + f("run_id") + " ?pr_run . "
    + '?d sf:scheme "WORKFLOW_EVENT" ; ' + f("correlation") + ' ?correlation ; '
    + f("event_kind") + ' "job-execution" ; ' + f("pr_number") + " ?pr ; " + f("phase") + ' "main" ; '
    + f("outcome") + ' "success" ; ' + f("completed_epoch_s") + " ?authoritative ; " + f("run_id") + " ?main_run . "
    + " } ORDER BY ?pr"
)

def scoped(query, correlation):
    # Insertion only of a pyoxigraph-escaped literal, not caller-provided SPARQL.
    from pyoxigraph import Literal
    return query.replace("WHERE {", "WHERE { VALUES ?correlation { " + str(Literal(correlation)) + " }", 1)
