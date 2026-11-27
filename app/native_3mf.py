"""Template-based Bambu Studio / Creality Print layer-tool-change projects.

Uses the slicers' custom_gcode_per_layer.xml ToolChange events, not facet paint.
"""
import json
import math
import os
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape
import numpy as np
from relief import validate, write_3mf
from colors import guide,layer_z

TARGETS = ('Bambu Studio / AMS', 'Creality Print / CFS', 'Flash Studio / Creator 5 Pro')

def load_template(path, count, target=None):
    with zipfile.ZipFile(path) as archive:
        info = archive.getinfo('Metadata/project_settings.config')
        if info.file_size > 10_000_000:
            raise ValueError('Template settings are too large.')
        settings = json.loads(archive.read(info))
        application = ''
        with archive.open('3D/3dmodel.model') as model:
            for event,element in ET.iterparse(model,events=('start','end')):
                if event == 'start' and element.tag.endswith('}resources'): break
                if event == 'end' and element.attrib.get('name') == 'Application':
                    application = element.text or ''
        expected = 'BambuStudio-' if target == TARGETS[0] else 'Creality_Print V'
        if target is not None and not application.startswith(expected):
            raise ValueError('Use a template saved by the selected slicer. Open and save it there first.')
        settings['_relief_template_application'] = application
    colors = settings.get('filament_colour')
    if not isinstance(colors,list) or len(colors) != count:
        raise ValueError(f'Save a project in your target slicer with exactly {count} project filaments, then select it as the template.')
    if not settings.get('printer_settings_id') or not settings.get('filament_settings_id'):
        raise ValueError('Template must be a saved slicer project with printer and filament profiles, not a geometry-only 3MF.')
    if len(settings.get('nozzle_diameter',[])) != 1:
        raise ValueError('This first native exporter supports single-nozzle AMS/CFS printer profiles only.')
    if len(settings['filament_settings_id']) != count:
        raise ValueError('Template filament profiles do not match its color slots.')
    return settings

def xml_bytes(root):
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)

def native_metadata(settings, colors, names, ends, layer, face_count, max_z=None):
    if (not math.isfinite(layer) or layer <= 0 or len(colors) != len(names)
            or len(ends) != len(colors) or not len(ends)
            or any(int(n)!=n or n<1 for n in ends) or np.any(np.diff(ends)<=0)):
        raise ValueError('Invalid layer/color schedule.')
    import re
    if any(not re.fullmatch(r'#[0-9A-Fa-f]{6}',color) for color in colors):
        raise ValueError('Invalid filament color.')
    from print_palette import filament_slots
    stage_colors=colors
    colors,slots=filament_slots(stage_colors)
    records=[getattr(c,'filament',None) for c in colors]
    if 'filament_settings_id' in settings and len(settings['filament_settings_id'])!=len(colors):
        raise ValueError('Printer settings must have one filament profile per unique print color.')
    settings = dict(settings)
    flash_studio=settings.pop('_relief_flash_studio',False)
    settings.pop('_relief_template_application',None)
    first=float(settings.pop('_relief_first_layer',layer))
    infill=float(settings.pop('_relief_infill',100))
    settings.pop('_relief_supports',None)  # Legacy option; relief exports disable supports.
    if not math.isfinite(first) or first<=0 or not math.isfinite(infill) or not 0<=infill<=100:
        raise ValueError('Invalid first-layer height or infill percentage.')
    settings.update(filament_colour=colors,layer_height=f'{layer:g}',
                    initial_layer_print_height=f'{first:g}',sparse_infill_density=f'{infill:g}%',
                    enable_support='0',print_sequence='by layer')
    # Creality's PresetBundle importer applies only declared differences over
    # a named preset. Ordering: process, each filament, then printer.
    differences=list(settings.get('different_settings_to_system',[]))
    differences=(differences+['']*(len(colors)+2))[:len(colors)+2]
    process_keys=set(filter(None,differences[0].split(';')))
    process_keys.update(('layer_height','initial_layer_print_height',
                         'sparse_infill_density','enable_support','print_sequence'))
    differences[0]=';'.join(sorted(process_keys))
    for index in range(1,len(colors)+1):
        keys=set(filter(None,differences[index].split(';')))
        keys.add('filament_colour')
        differences[index]=';'.join(sorted(keys))
    settings['different_settings_to_system']=differences
    # Do not copy plate-specific sequencing or a cached slicing result.
    config = ET.Element('config')
    obj = ET.SubElement(config,'object',id='2')
    def meta(parent,key,value):
        ET.SubElement(parent,'metadata',key=key,value=str(value))
    meta(obj,'name','Relief Studio color relief')
    meta(obj,'extruder',1)
    ET.SubElement(obj,'metadata',face_count=str(face_count))
    part = ET.SubElement(obj,'part',id='1',subtype='normal_part')
    meta(part,'name','Relief mesh')
    meta(part,'extruder',1)
    meta(part,'matrix','1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1')
    ET.SubElement(part,'mesh_stat',face_count=str(face_count),edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
    plate = ET.SubElement(config,'plate')
    meta(plate,'plater_id',1)
    meta(plate,'plater_name','Relief Studio')
    meta(plate,'locked','false')
    instance = ET.SubElement(plate,'model_instance')
    for key,value in [('object_id',2),('instance_id',0),('identify_id',1)]:
        meta(instance,key,value)
    changes = ET.Element('custom_gcodes_per_layer')
    plate = ET.SubElement(changes,'plate')
    ET.SubElement(plate,'plate_info',id='1')
    for i,end in enumerate(ends[:-1]):
        if slots[i]==slots[i+1]:continue
        if max_z is not None and float(layer_z(int(end)+1,layer,first))>max_z+1e-6:continue
        ET.SubElement(plate,'layer',top_z=f'{float(layer_z(int(end)+1,layer,first)):.9f}',type='2',
                      extruder=str(slots[i+1]),color=stage_colors[i+1],extra='',gcode='tool_change')
    ET.SubElement(plate,'mode',value='MultiAsSingle')
    instructions = guide(names,stage_colors,ends,layer,first)
    instructions += '\nStage to project filament slot: '+', '.join(f'{i+1} → {slot}' for i,slot in enumerate(slots))+'\n'
    from filament_records import filament_label
    instructions += '\nAssigned project filaments:\n'+'\n'.join(f'{i+1}. {filament_label(c)} ({c})' for i,c in enumerate(colors))+'\nLibrary identities/TD do not set slicer temperatures. Check each material profile before printing.\n'
    if max_z is not None:
        instructions += f'Actual mesh maximum: {max_z:.3f} mm. Schedule ranges above this height have no printed geometry; their tool changes are omitted.\n'
    instructions = instructions.replace('Color 3MF contains display materials; STL has no colors. Neither embeds automatic pauses or printer filament slots.',
        'Native project: numbered project filaments and layer tool changes are embedded. Physical tray mapping is selected in the slicer.')
    instructions += '\nTHIS NATIVE PROJECT includes slicer ToolChange events. Open as a project, slice, and verify the filament sequence. Do not add duplicate manual changes. Map project filaments to loaded AMS/CFS trays in the print dialog.\n'
    result = {'Metadata/project_settings.config':json.dumps(settings,indent=2).encode(),
            'Metadata/relief_filaments.json':json.dumps(dict(version=1,filaments=records,colors=colors,stage_slots=slots),indent=2).encode(),
            'Metadata/model_settings.config':xml_bytes(config),
            'Metadata/custom_gcode_per_layer.xml':xml_bytes(changes),
            'Metadata/relief_swap_guide.txt':instructions.encode()}
    if flash_studio:
        # Flash Studio's 3MF importer indexes range objects by ordinal (1),
        # independently of the 3MF resource/component object IDs.
        ranges=ET.Element('objects');obj=ET.SubElement(ranges,'object',id='1')
        bottom=0.
        for index,end in enumerate(ends):
            top=float(layer_z(end,layer,first))
            if max_z is not None:top=min(top,max_z)
            if top<=bottom+1e-9:break
            band=ET.SubElement(obj,'range',min_z=f'{bottom:.9f}',max_z=f'{top:.9f}')
            ET.SubElement(band,'option',opt_key='extruder').text=str(slots[index])
            # Flash Studio's layer settings UI dereferences this option on import.
            ET.SubElement(band,'option',opt_key='layer_height').text=f'{layer:g}'
            bottom=top
        result['Metadata/layer_config_ranges.xml']=xml_bytes(ranges)
        result.pop('Metadata/custom_gcode_per_layer.xml',None)
        result['Metadata/relief_swap_guide.txt']=(guide(names,stage_colors,ends,layer,first).split('Preview assumes')[0].replace(
            'Color 3MF contains display materials; STL has no colors. Neither embeds automatic pauses or printer filament slots.',
            'Flash Studio project: extruder assignments are embedded as height ranges on one relief mesh.')+
            '\nExperimental Creator 5 Pro export. Open as a project in Flash Studio. Verify the printer, each filament profile, height ranges, and sliced toolhead sequence before printing. Project colors 1-4 correspond to toolheads 1-4; verify their physical loading. No duplicate manual swaps are needed.\n'+
            'Stage to toolhead: '+', '.join(f'{i+1} -> {slot}' for i,slot in enumerate(slots))+'\n').encode()
    return result


def export_native(path, vertices, faces, template, target, colors, names, ends, layer, profile_settings=None):
    if target not in TARGETS:
        raise ValueError('Choose a supported slicer target.')
    if template is not None and Path(path).resolve() == Path(template).resolve():
        raise ValueError('Save to a new filename; do not overwrite the template.')
    from print_palette import filament_slots
    settings = dict(profile_settings) if profile_settings is not None else load_template(template,len(filament_slots(colors)[0]),target)
    if target==TARGETS[2]:
        if not settings.get('_relief_flash_studio') or settings.get('printer_model')!='Flashforge Creator 5 Pro' or len(settings.get('nozzle_diameter',[]))!=4:
            raise ValueError('Use Creator 5 Pro settings loaded from Flash Studio.')
        if len(filament_slots(colors)[0])>4:raise ValueError('Creator 5 Pro supports at most four unique filaments including the border.')
    validate(vertices,faces)
    max_z=float(vertices[:,2].max())
    if target==TARGETS[2] and max_z>float(settings.get('printable_height',256)):raise ValueError('Relief exceeds the Creator 5 Pro print height.')
    first=float(settings.get('_relief_first_layer',layer))
    physical=1+(max_z-first)/layer
    if max_z>float(layer_z(ends[-1],layer,first))+1e-6 or physical<1 or abs(physical-round(physical))>1e-5:
        raise ValueError('Mesh height does not match the color schedule.')
    metadata = native_metadata(settings,colors,names,ends,layer,len(faces),max_z=max_z)
    try:
        bed = np.array([[float(v) for v in p.split('x')] for p in settings['printable_area']])
        if bed.shape[1]!=2 or not np.isfinite(bed).all(): raise ValueError()
    except (KeyError,ValueError,IndexError):
        raise ValueError('Template has no readable printable area.')
    size = np.ptp(vertices[:,:2],axis=0)
    if np.any(size > np.ptp(bed,axis=0)):
        raise ValueError('Relief is larger than the template printer bed.')
    offset = (bed.min(axis=0)+bed.max(axis=0))/2-(vertices[:,:2].min(axis=0)+vertices[:,:2].max(axis=0))/2
    transform = f'1 0 0 0 1 0 0 0 1 {offset[0]:.9f} {offset[1]:.9f} 0'
    path = Path(path)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        geometry = Path(tmp)/'geometry.3mf'
        output = Path(tmp)/'native.3mf'
        write_3mf(geometry,vertices,faces)
        with zipfile.ZipFile(geometry) as source, zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as dest:
            for item in source.infolist():
                data = source.read(item)
                if item.filename == '3D/3dmodel.model':
                    application = escape(settings['_relief_template_application'])
                    header = f'<metadata name="Application">{application}</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><metadata name="Description">Generated by Relief Studio</metadata><resources>'
                    data = data.replace(b'<resources>',header.encode(),1)
                    data = data.replace(b'</resources><build><item objectid="1"/>',
                        ('<object id="2" type="model"><components><component objectid="1"/></components></object></resources><build><item objectid="2" printable="1" transform="'+transform+'"/>').encode())
                elif item.filename == '[Content_Types].xml':
                    data = data.replace(b'</Types>',b'<Default Extension="config" ContentType="application/octet-stream"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="txt" ContentType="text/plain"/><Default Extension="json" ContentType="application/json"/></Types>')
                dest.writestr(item.filename,data)
            for name,data in metadata.items(): dest.writestr(name,data)
        os.replace(output,path)
