# This code is a story covertor,it helps convert the raw data and categorises it to help mapping it in any graph,it helps make the process of mapping very easy as all data is categorised into the data that is helpful for plotting it in map

import json
import re


CRIME_KEYWORDS = {
    "victim": ["killed", "murdered", "dead", "victim", "injured", "assaulted", "abducted", "poisoned", "attacked", "stabbed", "shot", "died", "injury"],
    "suspect": ["suspect", "jealous", "rival", "killer", "no alibi", "unstable",
                "suspicious", "gang member", "armed", "thief", "burglar", "intruder", "criminal", "served", "prepared", "poisoned"],
    "friend": ["wife", "husband", "lover", "friend", "ally", "partner", "colleague", "companion", "loved"],
    "acquaintance": ["met", "talked", "spoke", "seen", "neighbor", "visitor", "customer", "observed"],
    "authority": ["queen", "officer", "detective", "police", "teacher", "judge", "lawyer", "sheriff"]
}


EVIDENCE_KEYWORDS = [
    "dagger", "knife", "sword", "gun", "pistol", "bullet", "letter", "note",
    "footprints", "shoeprint", "cup", "poison", "blood", "fabric", "fingerprint",
    "cctv", "recording", "wallet", "phone", "email", "key", "lockpick", "container", "juice"
]


ACTION_VERBS = [
    "met", "talked", "spoke", "argued", "fought", "quarreled", "saw",
    "observed", "found", "discovered", "served", "saved", "held", "witnessed",
    "prepared", "attacked", "killed", "poisoned", "drank", "arrived", "picked up"
]


def extract_names(sentence):
    """
    Extract multi-word and single-word names using capitalization and known patterns
    e.g. "Jughead", "Hiram Lodge", "Ms. Amy"
    """
    
    pattern = r'((?:Mr\.|Ms\.|Dr\.|Mrs\.)\s+[A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)*)|([A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)*)'
    matches = re.findall(pattern, sentence)
    names = set()
    for m in matches:
        name = m[0] if m[0] else m[1]
        if name:
            names.add(name.strip())
    return list(names)

def get_role(sentence):
    """Return the primary role of a person based on sentence context"""
    sentence_lower = sentence.lower()
    for role, keywords in CRIME_KEYWORDS.items():
        for kw in keywords:
            if kw in sentence_lower:
                return role
    return "other"

def get_name_description(name, sentence):
    """Attach crime keywords, relationships, or context to the name"""
    desc = []
    sentence_lower = sentence.lower()
    matched_keywords = []

    
    if "brother" in sentence_lower or "stepbrother" in sentence_lower:
        desc.append("stepbrother")
    if "wife" in sentence_lower or "husband" in sentence_lower:
        desc.append("spouse")
    if "lover" in sentence_lower or "loved" in sentence_lower:
        desc.append("romantic interest")
    if "killer" in sentence_lower or "stab" in sentence_lower or "armed" in sentence_lower or "poisoned" in sentence_lower:
        desc.append("prospective killer")
    if "suspect" in sentence_lower or "intruder" in sentence_lower or "gang member" in sentence_lower:
        desc.append("suspicious person")
    if "officer" in sentence_lower or "detective" in sentence_lower or "police" in sentence_lower or "sheriff" in sentence_lower:
        desc.append("law enforcement")

    
    for role, keywords in CRIME_KEYWORDS.items():
        for kw in keywords:
            if kw in sentence_lower and kw not in matched_keywords:
                matched_keywords.append(kw)

    full_desc = name
    if desc or matched_keywords:
        full_desc += ", " + ", ".join(desc + matched_keywords)
    return full_desc

def extract_actions(sentence):
    """Return list of action verbs in sentence, default to 'interacted'"""
    sentence_lower = sentence.lower()
    actions = [v for v in ACTION_VERBS if v in sentence_lower]
    return actions if actions else ["interacted"]


def story_to_graph(story):
    nodes = []
    edges = []
    node_map = {}
    node_counter = 0

    
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', story) if s.strip()]

    for sent in sentences:
        
        persons_in_sentence = extract_names(sent)

        
        for person in persons_in_sentence:
            if person not in node_map:
                node_map[person] = f"node_{node_counter}"
                role = get_role(sent)
                name_desc = get_name_description(person, sent)
                nodes.append({
                    "type": "node",
                    "id": f"node_{node_counter}",
                    "properties": {"type": "person", "name": name_desc, "role": role}
                })
                node_counter += 1

        
        for evidence in EVIDENCE_KEYWORDS:
            if evidence.lower() in sent.lower():
                evidence_node_name = f"{evidence} ({sent.strip()})"
                if evidence_node_name not in node_map:
                    node_map[evidence_node_name] = f"node_{node_counter}"
                    nodes.append({
                        "type": "node",
                        "id": f"node_{node_counter}",
                        "properties": {"type": "evidence", "name": evidence_node_name, "role": "evidence"}
                    })
                    node_counter += 1

                
                if persons_in_sentence:
                    actor = node_map[persons_in_sentence[0]]
                    evidence_node = node_map[evidence_node_name]
                    edges.append({
                        "type": "edge",
                        "source": actor,
                        "target": evidence_node,
                        "properties": {"type": "found", "observed": True, "weight": 1}
                    })
                    edges.append({
                        "type": "edge",
                        "source": evidence_node,
                        "target": actor,
                        "properties": {"type": "found_by", "observed": True, "weight": 1}
                    })

                
                for other in persons_in_sentence[1:]:
                    edges.append({
                        "type": "edge",
                        "source": evidence_node,
                        "target": node_map[other],
                        "properties": {"type": "related_to", "observed": True, "weight": 1}
                    })

        
        actions = extract_actions(sent)
        for i in range(len(persons_in_sentence)):
            for j in range(i + 1, len(persons_in_sentence)):
                src = node_map[persons_in_sentence[i]]
                tgt = node_map[persons_in_sentence[j]]
                for action in actions:
                    edges.append({
                        "type": "edge",
                        "source": src,
                        "target": tgt,
                        "properties": {"type": action, "observed": True, "weight": 1}
                    })
                    edges.append({
                        "type": "edge",
                        "source": tgt,
                        "target": src,
                        "properties": {"type": action, "observed": True, "weight": 1}
                    })

    return nodes + edges

# ----------------- EXAMPLE USAGE -----------------
if __name__ == "__main__":
    riverdale_story = """
During the chemistry club meeting, Jughead prepared juice containing cyanide. 
Archie drank the juice and died instantly. 
Betty drank the juice and also died instantly. 
Veronica drank half the juice but survived because her father, Hiram Lodge, arrived near the house and saw Jughead and FP holding Veronica and waking her. 
Jughead served the juice. 
All four students were part of the chemistry club, supervised by Ms. Amy, a good teacher. 
FP, Jughead's father, was with Jughead while preparing the juice. 
Neighbors saw Hiram near the house; Hiram has many enemies and is a cruel business tycoon. 
FP is a sheriff. 
There have been a series of killings in the area by a person called Black Hood, who may not be responsible for this incident. 
Betty has been Archie's friend since childhood. Veronica loved Archie, but Betty was Archie's girlfriend. 
A cyanide container is missing from the chemistry club.
"""

    graph = story_to_graph(riverdale_story)

   
    with open("riverdale_blackhood_graph.json", "w") as f:
        for entry in graph:
            json.dump(entry, f)
            f.write("\n")

    print("✅ Generalized crime JSON graph created: riverdale_blackhood_graph.json")
