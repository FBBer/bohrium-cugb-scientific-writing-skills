"""Place a large editable, source-computed quantitative result on a scientific slide."""
from decimal import Decimal
from pptx.util import Pt
from pptx.dml.color import RGBColor
from factcheck import calculate

def add(slide,deck,root,spec):
    from slides import box
    calculated=calculate(root,spec['measurement'])
    if not calculated['matches']:raise ValueError('Slide metric did not reproduce the declared value from the original cells.')
    boxxy=spec['box'];size=spec.get('size_pt',38)
    if type(size) not in (int,float) or not 12<=size<=100:raise ValueError('Set a readable metric font size in points.')
    shape=slide.shapes.add_textbox(*box(deck,boxxy));shape.name='Source-computed metric'
    frame=shape.text_frame;frame.margin_left=frame.margin_right=frame.margin_top=frame.margin_bottom=0;frame.word_wrap=True
    value=calculated['display_value']
    if spec.get('signed') and Decimal(value)>0:value='+'+value
    text=value+(' '+calculated['unit'] if calculated['unit'] else '')
    para=frame.paragraphs[0];run=para.add_run();run.text=text;run.font.size=Pt(size);run.font.bold=True
    run.font.color.rgb=RGBColor.from_string('175F64')
    if spec.get('label'):
        desc=frame.add_paragraph();desc.text=spec['label'];desc.font.size=Pt(17);desc.font.color.rgb=RGBColor.from_string('283A3F')
    return {'shape_id':shape.shape_id,'visible':text,'source_calculation':calculated}
