import json
pairs = json.load(open('uploads/pds-P300228.pdf.json'))
for i, p in enumerate(pairs):
    try:
        print(f"{i}. {p['key']} (Pg {p['provenance']['page_number']}) -> {p['value']}")
    except:
        pass
