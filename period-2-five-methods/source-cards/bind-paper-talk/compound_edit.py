"""Apply requested local corrections to original objects before mapping them to the real target template."""
from pathlib import Path
import shutil
import tempfile
from casework import read,write
from evidence import inside,digest

def build(plan,root,out,mode):
    from office_edit import adapt,edit_deck
    with tempfile.TemporaryDirectory() as folder:
        scratch=Path(folder); intermediate=scratch/'patched';intermediate.mkdir()
        if plan.get('chart_edits'):
            from chart_edit import build as edit_chart
            edit_chart(plan,root,intermediate,mode)
        else:
            edit_deck(plan,root,intermediate)
        original=inside(root,plan['starting_deck'])
        template=inside(root,plan['template'])
        shutil.copy2(template,intermediate/'target-template.pptx')
        adjusted={**plan,'starting_deck':'presentation.pptx','template':'target-template.pptx'}
        result=adapt(adjusted,intermediate,out)
        layout_changes=read(out/'edit-log.json')
        source_changes=read(intermediate/'edit-log.json')
        layout_changes.update({'original':plan['starting_deck'],'sha256':digest(original),'template':plan['template'],
                               'template_sha256':digest(template),'intermediate_sha256':digest(intermediate/'presentation.pptx'),
                               'changes':source_changes.get('changes',[]),'source_edit':source_changes})
        write(out/'edit-log.json',layout_changes)
    return result
