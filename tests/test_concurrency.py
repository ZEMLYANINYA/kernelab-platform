"""Real transactions on PostgreSQL. Approval is paused while it holds its locks."""
import threading
from unittest import mock

from django.db import connection, connections
from django.test import TransactionTestCase

from publication import services
from publication.models import Approval

from .base import World

WAIT = 15


class Races(World, TransactionTestCase):
    serialized_rollback = True

    def setUp(self):
        self.assertEqual(connection.vendor, "postgresql")
        self.setup_world()
        self.page = self.draft()
        self.submit(self.page)
        self.revision = self.fresh(self.page).latest_revision_id

    def run_in_thread(self, function):
        result = {}
        done = threading.Event()

        def target():
            try:
                function()
                result["error"] = None
            except Exception as exc:  # reported to the test thread
                result["error"] = exc
            finally:
                connections.close_all()
                done.set()

        threading.Thread(target=target, daemon=True).start()
        return done, result

    def paused_approval(self, reviewer):
        inside, release = threading.Event(), threading.Event()
        real = services._publish

        def slow(*args):
            inside.set()
            assert release.wait(WAIT)
            real(*args)

        patcher = mock.patch.object(services, "_publish", slow)
        patcher.start()
        self.addCleanup(patcher.stop)
        done, result = self.run_in_thread(
            lambda: services.approve(self.page.pk, self.revision, reviewer.pk))
        self.assertTrue(inside.wait(WAIT), result)
        return release, done, result

    def finish(self, *pairs):
        for done, result in pairs:
            self.assertTrue(done.wait(WAIT))

    def test_two_reviewers_publish_once(self):
        release, done1, first = self.paused_approval(self.editor)
        done2, second = self.run_in_thread(
            lambda: services.approve(self.page.pk, self.revision, self.editor2.pk))
        self.assertFalse(done2.wait(1), "second approval must wait for the page lock")
        release.set()
        self.finish((done1, first), (done2, second))
        self.assertIsNone(first["error"])
        self.assertIsInstance(second["error"], services.Denied)
        self.assertEqual(Approval.objects.count(), 1)

    def test_save_during_approval_stays_a_draft(self):
        release, done1, first = self.paused_approval(self.editor)
        done2, second = self.run_in_thread(
            lambda: self.edit(self.page, self.author, body="<p>late</p>"))
        self.assertFalse(done2.wait(1), "save must wait for the page lock")
        release.set()
        self.finish((done1, first), (done2, second))
        self.assertEqual((first["error"], second["error"]), (None, None))
        page = self.fresh(self.page)
        self.assertTrue(page.live)
        self.assertEqual(page.live_revision_id, self.revision)
        self.assertNotEqual(page.latest_revision_id, self.revision)
        self.assertEqual(page.body, "<p>first</p>")

    def test_revision_committed_first_refuses_the_stale_approval(self):
        self.edit(self.page, self.author, body="<p>newer</p>")
        done, result = self.run_in_thread(
            lambda: services.approve(self.page.pk, self.revision, self.editor.pk))
        self.finish((done, result))
        self.assertIsInstance(result["error"], services.Denied)
        self.assertFalse(self.fresh(self.page).live)

    def test_role_revocation_waits_for_the_approval(self):
        release, done1, first = self.paused_approval(self.editor)
        done2, second = self.run_in_thread(lambda: self.editor.groups.clear())
        self.assertFalse(done2.wait(1), "revocation must wait for the membership lock")
        release.set()
        self.finish((done1, first), (done2, second))
        self.assertEqual((first["error"], second["error"]), (None, None))
