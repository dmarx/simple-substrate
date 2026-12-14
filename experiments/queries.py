"""Native Cypher, not a custom query grammar.

The full and localized queries are deliberately independently specified.
Only the localized variant of this ONE known rule has a dependency contract.
"""
FULL = """
MATCH (c:SSPilot:Claim)
WHERE c.active = true AND NOT EXISTS {
    MATCH (c)-[:SUPPORTS]->(e:SSPilot:Evidence)
    WHERE e.active = true
}
RETURN c.id AS id ORDER BY id
"""

LOCAL = """
UNWIND $subjects AS subject
MATCH (c:SSPilot:Claim {id: subject})
WHERE c.active = true AND NOT EXISTS {
    MATCH (c)-[:SUPPORTS]->(e:SSPilot:Evidence)
    WHERE e.active = true
}
RETURN DISTINCT c.id AS id ORDER BY id
"""

# Some motivating query shapes; not a substitute for actual Luria inquiry
# queries. This path/aggregate query is exercised by the tests.
SHARED_EVIDENCE = """
MATCH (a:SSPilot:Claim)-[:SUPPORTS]->(e:SSPilot:Evidence)
      <-[:SUPPORTS]-(b:SSPilot:Claim)
WHERE a.id < b.id AND e.active = true
RETURN a.id AS a, b.id AS b, count(DISTINCT e) AS shared
ORDER BY a, b
"""
