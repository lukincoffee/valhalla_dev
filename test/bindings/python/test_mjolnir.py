"""Tests for valhalla.utils.mjolnir (tile building bindings)."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from valhalla.utils.mjolnir import BuildStage, TileBuilder


class TestBuildStage(unittest.TestCase):
    """BuildStage enum sanity checks."""

    def test_all_values_distinct(self):
        stages = [
            BuildStage.INITIALIZE,
            BuildStage.PARSE_WAYS,
            BuildStage.PARSE_RELATIONS,
            BuildStage.PARSE_NODES,
            BuildStage.CONSTRUCT_EDGES,
            BuildStage.BUILD,
            BuildStage.ENHANCE,
            BuildStage.FILTER,
            BuildStage.TRANSIT,
            BuildStage.BSS,
            BuildStage.HIERARCHY,
            BuildStage.SHORTCUTS,
            BuildStage.RESTRICTIONS,
            BuildStage.ELEVATION,
            BuildStage.VALIDATE,
            BuildStage.CLEANUP,
        ]
        values = [s.value for s in stages]
        self.assertEqual(len(values), len(set(values)),
                         "All BuildStage values must be unique")

    def test_ordering(self):
        self.assertEqual(BuildStage.INITIALIZE.value, 0)
        self.assertEqual(BuildStage.CLEANUP.value, 15)
        prev = -1
        for stage in (
            BuildStage.INITIALIZE,
            BuildStage.PARSE_WAYS,
            BuildStage.PARSE_RELATIONS,
            BuildStage.PARSE_NODES,
            BuildStage.CONSTRUCT_EDGES,
            BuildStage.BUILD,
            BuildStage.ENHANCE,
            BuildStage.FILTER,
            BuildStage.TRANSIT,
            BuildStage.BSS,
            BuildStage.HIERARCHY,
            BuildStage.SHORTCUTS,
            BuildStage.RESTRICTIONS,
            BuildStage.ELEVATION,
            BuildStage.VALIDATE,
            BuildStage.CLEANUP,
        ):
            self.assertGreater(stage.value, prev,
                               f"{stage} must follow previous stage")
            prev = stage.value


class TestTileBuilderConfig(unittest.TestCase):
    """TileBuilder config validation (no PBF needed)."""

    def test_dict_config_with_tile_dir(self):
        config = {"mjolnir": {"tile_dir": "/tmp/test_tiles"}}
        builder = TileBuilder(config)
        self.assertIsNotNone(builder._config_path)
        if builder._temp_file_path:
            os.unlink(builder._temp_file_path)

    def test_dict_config_missing_tile_dir(self):
        config = {"mjolnir": {"concurrency": 4}}
        with self.assertRaises(ValueError) as exc:
            TileBuilder(config)
        self.assertIn("tile_dir", str(exc.exception))

    def test_dict_config_no_mjolnir(self):
        config = {"loki": {"actions": ["route"]}}
        with self.assertRaises(ValueError):
            TileBuilder(config)

    def test_path_config(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False
        ) as f:
            json.dump({"mjolnir": {"tile_dir": "/tmp/test"}}, f)
            config_path = f.name
        try:
            builder = TileBuilder(Path(config_path))
            self.assertIsNone(builder._temp_file_path)
        finally:
            os.unlink(config_path)

    def test_str_config_nonexistent_file(self):
        with self.assertRaises(FileNotFoundError):
            TileBuilder("/nonexistent/path.json")

    def test_invalid_type_number(self):
        with self.assertRaises(TypeError):
            TileBuilder(12345)

    def test_invalid_type_none(self):
        with self.assertRaises(TypeError):
            TileBuilder(None)

    def test_json_string_config(self):
        config_str = json.dumps({"mjolnir": {"tile_dir": "/tmp/test"}})
        builder = TileBuilder(config_str)
        self.assertIsNone(builder._temp_file_path)


if __name__ == "__main__":
    unittest.main()
