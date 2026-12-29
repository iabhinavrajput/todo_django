from django.test import Client, TestCase
from django.urls import reverse

from .models import Task


class TaskActionTests(TestCase):
    def setUp(self):
        self.open_task = Task.objects.create(title='Buy milk')
        self.done_task = Task.objects.create(title='Pay rent', completed=True)
        self.actions = [
            reverse('complete_task', args=[self.open_task.id]),
            reverse('uncheck_task', args=[self.done_task.id]),
            reverse('delete_task', args=[self.open_task.id]),
            reverse('delete_all_tasks'),
        ]

    def assert_nothing_changed(self):
        self.assertEqual(
            list(Task.objects.order_by('id').values_list('title', 'completed')),
            [('Buy milk', False), ('Pay rent', True)],
        )

    def test_opening_a_link_changes_nothing(self):
        for url in self.actions:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
                self.assert_nothing_changed()

    def test_post_without_csrf_token_is_refused(self):
        client = Client(enforce_csrf_checks=True)
        for url in self.actions:
            with self.subTest(url=url):
                self.assertEqual(client.post(url).status_code, 403)
                self.assert_nothing_changed()

    def test_complete(self):
        self.assertRedirects(self.client.post(self.actions[0]), reverse('task_list'))
        self.open_task.refresh_from_db()
        self.assertTrue(self.open_task.completed)

    def test_uncheck(self):
        self.assertRedirects(self.client.post(self.actions[1]), reverse('task_list'))
        self.done_task.refresh_from_db()
        self.assertFalse(self.done_task.completed)

    def test_delete_removes_only_that_task(self):
        self.assertRedirects(self.client.post(self.actions[2]), reverse('task_list'))
        self.assertEqual(list(Task.objects.all()), [self.done_task])

    def test_delete_all(self):
        self.assertRedirects(self.client.post(self.actions[3]), reverse('task_list'))
        self.assertFalse(Task.objects.exists())

    def test_page_has_a_form_for_each_action(self):
        page = self.client.get(reverse('task_list'))
        for url in self.actions:
            with self.subTest(url=url):
                self.assertContains(page, f'<form method="POST" action="{url}"')
                self.assertNotContains(page, f'href="{url}"')

    def test_delete_all_is_hidden_when_there_are_no_tasks(self):
        Task.objects.all().delete()
        self.assertNotContains(self.client.get(reverse('task_list')), reverse('delete_all_tasks'))
