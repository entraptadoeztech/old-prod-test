import unittest
from pathlib import Path

from download_daboss_assets import (
    _data_asset_entries,
    build_jobs,
    parse_assets_source,
)


class AssetDiscoveryTests(unittest.TestCase):
    def test_unknown_type_with_full_url_is_downloadable(self):
        jobs, problems = build_jobs(
            "https://cdn.example/assets/",
            {
                "custom-model": {
                    "type": "futureModel",
                    "fullURL": "https://cdn.example/models/hero.glb",
                }
            },
            {"futureModel"},
        )

        self.assertEqual(problems, [])
        self.assertEqual(
            [job["path"] for job in jobs],
            ["external/cdn.example/models/hero.glb"],
        )

    def test_unknown_type_accepts_absolute_nested_url(self):
        jobs, problems = build_jobs(
            "https://cdn.example/assets/",
            {
                "custom-model": {
                    "type": "futureModel",
                    "url": "https://other.example/models/hero.glb",
                }
            },
            {"futureModel"},
        )

        self.assertEqual(problems, [])
        self.assertEqual(
            [job["url"] for job in jobs],
            ["https://other.example/models/hero.glb"],
        )

    def test_nested_game_data_asset_descriptors_are_discovered(self):
        catalog = {
            "futureCollection": [
                {
                    "ID": 42,
                    "metadata": {
                        "assets": {
                            "highQuality": {
                                "resourceType": "meshStream",
                                "files": [
                                    {"download": {"path": "v1/models/hero.glb"}},
                                    {"url": "v1/models/hero.material"},
                                ],
                            }
                        }
                    },
                }
            ]
        }

        entries = _data_asset_entries(catalog)
        jobs, problems = build_jobs(
            "https://cdn.example/assets/",
            entries,
            {"meshStream"},
        )

        self.assertEqual(problems, [])
        self.assertEqual(
            [job["path"] for job in jobs],
            ["v1/models/hero.glb", "v1/models/hero.material"],
        )

    def test_untyped_descriptor_with_explicit_resource_path_is_kept(self):
        entries = _data_asset_entries(
            {
                "newAssets": [
                    {
                        "ID": "terrain",
                        "metadata": {
                            "assets": {
                                "default": {
                                    "resource": {
                                        "path": "v2/terrain/chunk.data"
                                    }
                                }
                            }
                        },
                    }
                ]
            }
        )

        jobs, problems = build_jobs(
            "https://cdn.example/assets/",
            entries,
            {"newAssets"},
        )

        self.assertEqual(problems, [])
        self.assertEqual([job["path"] for job in jobs], ["v2/terrain/chunk.data"])

    def test_javascript_asset_type_alias_is_parsed_dynamically(self):
        source = """
        this._assets = {
            "future-model": { assetType: "futureModel", url: "models/a.usdz" },
        };
        """

        base, entries = parse_assets_source(Path("/tmp/game.min.js"), source)
        jobs, problems = build_jobs(base, entries, {"futureModel"})

        self.assertEqual(problems, [])
        self.assertEqual([job["path"] for job in jobs], ["models/a.usdz"])


if __name__ == "__main__":
    unittest.main()
