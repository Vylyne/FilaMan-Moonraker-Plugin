"""Exercise the shipped group reporting methods without FilaMan dependencies."""

import ast
import pathlib
import typing
import unittest


source = pathlib.Path(__file__).parents[1] / 'moonraker_filaman' / 'driver.py'
tree = ast.parse(source.read_text(encoding='utf-8'))
driver = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Driver')
methods = [node for node in driver.body if isinstance(node, ast.FunctionDef)
           and node.name in {'_build_ams_info', '_slot_to_ids'}]
probe = ast.ClassDef(name='Probe', bases=[], keywords=[], body=methods, decorator_list=[])
module = ast.fix_missing_locations(ast.Module(body=[probe], type_ignores=[]))
scope = {'Any': typing.Any}
exec(compile(module, str(source), 'exec'), scope)
Probe = scope['Probe']


class ToolheadGroupTests(unittest.TestCase):
    def report(self, slots):
        driver = Probe()
        driver._slots = slots
        return driver._build_ams_info()

    def test_two_tools_are_advertised_as_active_group_zero(self):
        slots = [{'slot_index': '0-0', 'slot_kind': 'toolhead'},
                 {'slot_index': '0-1', 'slot_kind': 'toolhead'}]
        report = self.report(slots)
        self.assertEqual(report['ams_count'], 1)
        self.assertEqual(report['slot_count'], 2)
        self.assertEqual([(g['ams_id'], g['tray_count']) for g in report['ams_units']], [(0, 2)])
        # Core deactivates a slot if its unit is absent from this list.
        units = {g['ams_id'] for g in report['ams_units']}
        self.assertTrue(all(int(s['slot_index'].split('-')[0]) in units for s in slots))

    def test_toolheads_and_trays_keep_both_groups(self):
        slots = [{'slot_index': f'0-{i}', 'slot_kind': 'toolhead'} for i in range(2)]
        slots += [{'slot_index': f'1-{i}', 'slot_kind': 'tray'} for i in range(6)]
        report = self.report(slots)
        self.assertEqual(report['ams_count'], 2)
        self.assertEqual(report['slot_count'], 8)
        self.assertEqual([(g['ams_id'], g['tray_count']) for g in report['ams_units']], [(0, 2), (1, 6)])

    def test_tray_only_printer_retains_its_group(self):
        report = self.report([{'slot_index': f'1-{i}', 'slot_kind': 'tray'} for i in range(4)])
        self.assertEqual([(g['ams_id'], g['tray_count']) for g in report['ams_units']], [(1, 4)])

    def test_manual_noncontiguous_groups_are_not_renumbered(self):
        report = self.report([{'slot_index': '7-0', 'slot_kind': 'toolhead'},
                              {'slot_index': '2-0', 'slot_kind': 'tray'}])
        self.assertEqual([(g['ams_id'], g['tray_count']) for g in report['ams_units']], [(2, 1), (7, 1)])

    def test_empty_snapshot_advertises_no_groups(self):
        report = self.report([])
        self.assertEqual(report['ams_units'], [])
        self.assertEqual(report['ams_count'], 0)


if __name__ == '__main__':
    unittest.main()
