"""Tests for catalogue.py. Run with: python -m unittest test_catalogue -v"""

import contextlib
import io
import unittest
from unittest import mock

import catalogue


class CatalogueTests(unittest.TestCase):
    def test_find_projects_skips_templates_and_hidden_folders(self):
        projects = catalogue.find_projects()
        self.assertIn("meetplan", projects)
        self.assertNotIn("_template", projects)

    def test_unknown_project_is_refused(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
            catalogue.turn_on("no-such-project")

    def test_project_without_page_cannot_be_switched_on(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
            catalogue.turn_on("minidb")

    def test_on_does_nothing_when_already_running(self):
        with mock.patch.object(catalogue, "is_on", return_value=True), \
                mock.patch.object(catalogue, "docker") as docker, \
                contextlib.redirect_stdout(io.StringIO()):
            catalogue.turn_on("meetplan")
        docker.assert_not_called()

    def test_on_builds_and_runs_with_its_own_names(self):
        with mock.patch.object(catalogue, "is_on", return_value=False), \
                mock.patch.object(catalogue, "docker") as docker, \
                contextlib.redirect_stdout(io.StringIO()):
            catalogue.turn_on("meetplan")

        build, run = docker.call_args_list
        self.assertEqual(build.args[:4], ("build", "-t", "meetplan", str(catalogue.PROJECTS_DIR / "meetplan")))
        run_args = run.args
        self.assertEqual(run_args[run_args.index("--name") + 1], "meetplan")
        self.assertIn("127.0.0.1:5173:5173", run_args)
        self.assertIn("meetplan-data:/home/runner", run_args)
        self.assertIn("MEETPLAN_DB=/home/runner/meetplan.db", run_args)

    def test_name_prefix_changes_container_and_volume(self):
        with mock.patch.object(catalogue, "NAME_PREFIX", "test-"):
            self.assertEqual(catalogue.container_name("meetplan"), "test-meetplan")
            self.assertEqual(catalogue.volume_name("meetplan"), "test-meetplan-data")

    def test_off_does_nothing_when_already_off(self):
        with mock.patch.object(catalogue, "is_on", return_value=False), \
                mock.patch.object(catalogue, "docker") as docker, \
                contextlib.redirect_stdout(io.StringIO()):
            catalogue.turn_off("meetplan")
        docker.assert_not_called()

    def test_off_stops_only_the_catalogue_container(self):
        with mock.patch.object(catalogue, "is_on", return_value=True), \
                mock.patch.object(catalogue, "docker") as docker, \
                contextlib.redirect_stdout(io.StringIO()):
            catalogue.turn_off("meetplan")
        docker.assert_called_once_with("stop", "meetplan")

    def test_list_shows_unknown_when_docker_is_missing(self):
        out = io.StringIO()
        with mock.patch.object(catalogue, "is_on", side_effect=FileNotFoundError), \
                contextlib.redirect_stdout(out):
            catalogue.show_list()
        self.assertIn("unknown", out.getvalue())
        self.assertIn("minidb", out.getvalue())


if __name__ == "__main__":
    unittest.main()
