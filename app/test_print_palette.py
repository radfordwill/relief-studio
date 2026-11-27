import json
import unittest
import xml.etree.ElementTree as ET
from native_3mf import native_metadata
from print_palette import filament_slots

class ReuseTests(unittest.TestCase):
    def test_closest_assigned_color(self):
        from print_palette import closest_color,ranked_colors
        rows=[dict(color=c) for c in ['#000000','#ffff00','#FFFFFF','#ffffff']]
        self.assertEqual(closest_color(rows,(240,220,20)),'#ffff00')
        self.assertEqual(closest_color(rows,'#fefefe'),'#FFFFFF')
        self.assertEqual(len(ranked_colors(rows,'#ffffff')),3)
        self.assertIsNone(closest_color([],'#123456'))

    def test_repeated_paint_and_border_reuse_slots(self):
        colors=['#000000','#ffffff','#FF0000','#000000','#FFFFFF']
        palette,slots=filament_slots(colors)
        self.assertEqual(slots,[1,2,3,1,2])
        settings=dict(filament_settings_id=['PLA']*3,nozzle_temperature=['210']*3,
                      different_settings_to_system=['']*5,_relief_first_layer=.2)
        data=native_metadata(settings,colors,['Black','White','Red','Paint','Border'],[3,5,7,9,11],.1,12)
        config=json.loads(data['Metadata/project_settings.config'])
        self.assertEqual(config['filament_colour'],palette)
        self.assertEqual(len(config['filament_settings_id']),3)
        events=ET.fromstring(data['Metadata/custom_gcode_per_layer.xml']).findall('plate/layer')
        self.assertEqual([e.get('extruder') for e in events],['2','3','1','2'])
        self.assertEqual([float(e.get('top_z')) for e in events],[.5,.7,.9,1.1])

    def test_same_color_adjacent_stages_skip_swap(self):
        data=native_metadata({},['#ffffff','#FFFFFF'],['Paint','Border'],[3,5],.1,12)
        self.assertEqual(json.loads(data['Metadata/project_settings.config'])['filament_colour'],['#ffffff'])
        self.assertEqual(ET.fromstring(data['Metadata/custom_gcode_per_layer.xml']).findall('plate/layer'),[])

    def test_unused_upper_stage_has_no_tool_change(self):
        data=native_metadata({},['#000000','#FFFFFF'],['Base','Unused'],[3,5],.1,12,max_z=.3)
        self.assertEqual(ET.fromstring(data['Metadata/custom_gcode_per_layer.xml']).findall('plate/layer'),[])
