"""Read slide content as native objects, table cells, chart data points and speaker notes."""
from hashlib import sha256
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

def flat_shapes(shapes):
    for obj in shapes:
        if obj.shape_type==MSO_SHAPE_TYPE.GROUP:
            yield from flat_shapes(obj.shapes)
        else:yield obj

def content(path):
    records=[]
    for page,slide in enumerate(Presentation(path).slides,1):
        data={}
        for shape in flat_shapes(slide.shapes):
            record={'name':shape.name,'kind':str(shape.shape_type),'fields':{}}
            fields=record['fields'];sid=shape.shape_id
            if shape.has_table:
                for i,row in enumerate(shape.table.rows,1):
                    for j,cell in enumerate(row.cells,1):fields[f'cell/{i}/{j}']=cell.text
            elif shape.has_chart:
                for k,plot in enumerate(shape.chart.plots):
                    try:categories=[str(c.label) for c in plot.categories]
                    except (AttributeError,ValueError):categories=[]
                    for j,cat in enumerate(categories):fields[f'category/{k}/{j}']=cat
                    for j,series in enumerate(plot.series):
                        fields[f'series/{k}/{j}']=series.name
                        for z,val in enumerate(series.values):fields[f'value/{k}/{j}/{z}']=val
            elif shape.shape_type==MSO_SHAPE_TYPE.PICTURE:
                fields['image']=sha256(shape.image.blob).hexdigest()
            elif shape.has_text_frame:fields['text']=shape.text
            data[sid]=record
        frame=slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
        records.append({'number':page,'objects':data,'notes':frame.text if frame is not None else ''})
    return records
