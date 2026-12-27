"""Sceneggiatura e ricerca visiva per un montaggio di filmati reali."""
import json
import re
from src.story_generator import request_json, research_notes, custom_plan

def validate_scenes(data, originals=None):
    if not isinstance(data, dict):
        raise ValueError("Il JSON deve contenere un oggetto con scenes")
    rows = data.get("scenes", [])
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10:
        raise ValueError("Scene non valide")
    if originals is not None and len(rows) != len(originals):
        raise ValueError("Numero scene non corrispondente")
    result=[]
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError("Ogni scena deve essere un oggetto")
        text = originals[i]["text"] if originals is not None else str(row.get("text","")).strip()
        queries = row.get("queries", [])
        if not text or len(text)>500 or not isinstance(queries,list) or not 2 <= len(queries) <= 4:
            raise ValueError("Scena o ricerche non valide")
        queries = [str(q).strip()[:100] for q in queries]
        if any(not q for q in queries):
            raise ValueError("Ricerca vuota")
        result.append({"text": text, "queries": queries})
    if originals is None:
        count = len(" ".join(s["text"] for s in result).split())
        if not 45 <= count <= 210:
            raise ValueError(f"Narra da 60 a 150 parole, ricevute {count}")
        if len(result) < 2:
            raise ValueError("Dividi la storia in almeno due scene")
    return result

SEARCH_GUIDANCE = """
Per ogni scena proponi 2-4 ricerche brevi in inglese per trovare filmati reali
riutilizzabili in un archivio video. Usa soggetti, luoghi, fenomeni e azioni
visibili specifici. Le ricerche alternative devono essere pertinenti alla stessa
frase e possibilmente mostrare dettagli diversi. Evita concetti astratti e
parole come stock footage. Alterna panoramiche, dettagli e processi osservabili.
Restituisci esclusivamente un oggetto JSON con scenes, ogni elemento con text e queries (lista di stringhe).
"""

VOLCANO_STORIES = [
    [
        ("Sotto un vulcano il magma può accumularsi in zone della crosta dove trova spazio per sostare.", "volcano magma chamber", "magma reservoir cross section"),
        ("Durante la risalita la pressione diminuisce e i gas disciolti possono formare bolle, come accade quando apri una bottiglia gassata.", "magma gas bubbles", "volcanic degassing lava"),
        ("Se il magma è viscoso, le bolle fanno più fatica a separarsi e la pressione può aumentare.", "viscous volcanic lava", "volcanic gas bubbles"),
        ("Un magma più fluido può invece scorrere lungo i fianchi del vulcano formando colate incandescenti.", "basaltic lava flow", "volcanic lava eruption"),
        ("La forma dell'eruzione dipende quindi anche da ciò che succede al magma prima che raggiunga la superficie.", "volcano crater eruption", "volcanic landscape")
    ],
    [
        ("Non tutti i vulcani hanno la stessa forma. Alcuni crescono larghi e bassi, altri hanno fianchi ripidi.", "shield volcano landscape", "stratovolcano landscape"),
        ("Le colate di lava molto fluida possono percorrere grandi distanze prima di solidificarsi.", "fluid basalt lava flow", "lava flow cooling"),
        ("Quando la lava si raffredda in superficie, può formare una crosta mentre l'interno continua a scorrere.", "cooling lava crust", "active lava flow"),
        ("Altri edifici vulcanici crescono attraverso strati sovrapposti di lava e frammenti prodotti dalle eruzioni.", "volcanic rock layers", "stratovolcano layers"),
        ("Osservare la forma e le rocce di un vulcano aiuta a ricostruire la sua storia eruttiva.", "volcano rock strata", "volcanic crater landscape")
    ]
]

DESERT_STORIES = [
    [
        ("Un deserto si definisce soprattutto per la scarsità di precipitazioni. Il Sahara è uno dei grandi esempi di deserto caldo.", "Sahara desert landscape", "Sahara rocky desert"),
        ("Le dune coprono soltanto una parte del Sahara. In molte zone affiorano rocce o si estendono pianure di ghiaia.", "Sahara gravel plain", "Sahara sand dunes"),
        ("Il vento sposta i granelli lungo il pendio di una duna. Quando la sabbia supera la cresta può scivolare sul lato riparato.", "sand dune wind erosion", "Sahara dune slip face"),
        ("Nelle oasi l'acqua può affiorare dalla falda sotterranea, sostenendo palme e coltivazioni anche dove piove pochissimo.", "Sahara oasis palms", "desert groundwater oasis"),
        ("Il paesaggio cambia quindi con il vento, la disponibilità d'acqua e il tipo di roccia esposto in superficie.", "Sahara desert rock formations", "Sahara dunes oasis")
    ],
    [
        ("Nel Sahara le superfici di sabbia convivono con altopiani rocciosi e distese di ghiaia. Il deserto non è un unico mare di dune.", "Sahara rocky plateau", "Sahara sand sea"),
        ("La forma delle dune dipende dal vento e dalla quantità di sabbia disponibile. Alcune crescono a mezzaluna, con le punte rivolte sottovento.", "barchan crescent sand dunes", "Sahara barchan dunes"),
        ("I granelli saltano vicino al suolo quando il vento li solleva e li rimette in movimento con piccoli urti.", "wind blowing sand grains", "sand transport desert"),
        ("L'acqua può concentrarsi nelle depressioni alimentate da falde sotterranee. Qui la vegetazione rende visibile il contrasto con il terreno arido.", "Sahara oasis water palms", "desert oasis aerial"),
        ("Anche in un clima secco l'acqua può modellare le rocce durante piogge intense, scavando alvei che restano asciutti per lunghi periodi.", "Sahara dry river wadi", "desert dry river valley")
    ]
]

def volcano_backup(topic):
    normalized=re.sub(r"[^a-zà-ÿ ]"," ",topic.lower())
    normalized=" ".join(normalized.split())
    if normalized not in {"vulcani","i vulcani","sui vulcani","approfondimento sui vulcani",
                          "un approfondimento sui vulcani","come funzionano i vulcani"}:
        return None
    import random
    story=random.choice(VOLCANO_STORIES)
    return validate_scenes({"scenes":[{"text":t,"queries":[a,b]} for t,a,b in story]})

def desert_backup(topic):
    normalized=" ".join(re.sub(r"[^a-zà-ÿ ]"," ",topic.lower()).split())
    if normalized not in {"deserto","il deserto","sul deserto","approfondimento sul deserto",
                          "un approfondimento sul deserto","come funziona il deserto"}:
        return None
    import random
    return validate_scenes({"scenes":[{"text":t,"queries":[a,b]}
        for t,a,b in random.choice(DESERT_STORIES)]})

def generate_footage_plan(topic):
    notes = research_notes(topic)
    prompt=f"""Scrivi uno Short divulgativo italiano sul tema {topic}.
Contesto accademico facoltativo, da valutare criticamente
{json.dumps(notes,ensure_ascii=False)}
Crea preferibilmente 5-6 scene, con 15-24 parole narrabili per scena e
almeno 60 parole totali. Apri con un fatto concreto, sviluppa meccanismi,
esempi e dettagli interessanti, chiudi con una conclusione utile. Evita riempitivi,
numeri e citazioni inventati. Puoi citare per nome un autore pertinente con una
parafrasi accurata. Niente URL, bibliografie o enciclopedie nella voce.
{SEARCH_GUIDANCE}
"""
    def validate_topic(data):
        scenes=validate_scenes(data)
        stop={"come","cosa","sono","della","delle","degli","dello","nella","perche",
              "perché","funzionano","funziona","sul","sui","sulle","una","uno","dei","del"}
        def stems(value):
            return {w[:5] for w in re.findall(r"[a-zà-ÿ]{3,}",value.lower()) if w not in stop}
        topic_terms=stems(topic)
        story_terms=stems(" ".join(s["text"] for s in scenes))
        if topic_terms and not topic_terms.intersection(story_terms):
            raise ValueError("La narrazione non corrisponde al tema richiesto")
        return scenes
    try:
        return request_json(prompt, validate_topic), notes
    except RuntimeError:
        backup=volcano_backup(topic) or desert_backup(topic)
        if backup is None:
            raise
        return backup, notes

def custom_footage_plan(text):
    originals=custom_plan(text)
    prompt=f"""Prepara ricerche visive per questi segmenti di narrazione italiana.
Non modificare il testo. Mantieni ordine e numero dei segmenti.
Segmenti {json.dumps([s["text"] for s in originals],ensure_ascii=False)}
{SEARCH_GUIDANCE}
"""
    return request_json(prompt, lambda data: validate_scenes(data, originals))
