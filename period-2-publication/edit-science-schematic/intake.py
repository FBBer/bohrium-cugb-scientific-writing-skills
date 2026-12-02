"""Describe the requested output and each original asset before choosing a drawing or slide layout."""
from pathlib import Path
from brief import contract_keys

ROLES = {
    '.csv': 'table', '.tsv': 'table', '.xlsx': 'table', '.ods': 'table',
    '.svg': 'vector', '.pptx': 'slides', '.pdf': 'source pages',
    '.png': 'image', '.tiff': 'image', '.tif': 'image', '.jpg': 'image', '.jpeg': 'image',
    '.docx': 'document', '.md': 'text', '.txt': 'text', '.json': 'records',
}

def production_brief(case, inventory, topic):
    material = []
    for name, metadata in sorted(inventory.items()):
        if name not in {'case.json', 'task.md'}:
            material.append({'file': name, 'role': ROLES.get(Path(name).suffix.lower(), 'attachment'),
                             'sha256': metadata['sha256'], 'bytes': metadata['bytes']})
    requests = {key: case[key] for key in ('requirements', 'expected_artifacts', 'constraints', 'audience', 'duration_seconds') if key in case}
    return {'case_id': case['case_id'], 'purpose': topic['aim'], 'questions': topic['questions'],
            'acceptance': topic['acceptance'], 'required_fields': contract_keys(case.get('output_contract', {})),
            'case_requests': requests, 'materials': material}
