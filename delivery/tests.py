from django.test import TestCase, Client
from django.urls import reverse
from django.core.cache import cache
from datetime import date, timedelta
from unittest.mock import Mock, patch
from delivery.models import Customer, JobNotification, SavedJob, JobApplication, Restaurant, Item


class JobifyTests(TestCase):
    def setUp(self):
        self.client = Client()
        cache.clear()
        self.arbeitnow_get_patcher = patch('delivery.views.requests.get')
        self.mock_arbeitnow_get = self.arbeitnow_get_patcher.start()
        api_response = Mock()
        api_response.json.return_value = {'data': []}
        self.mock_arbeitnow_get.return_value = api_response
        self.addCleanup(self.arbeitnow_get_patcher.stop)

        # Create Admin user
        self.admin_user = Customer.objects.create(
            username='admin_test',
            password='adminpassword',
            email='admin@jobtracker.com',
            mobile='9998887770',
            address='Corporate HQ, Bangalore',
            role='admin'
        )

        # Create Job Seeker user
        self.job_seeker = Customer.objects.create(
            username='seeker_test',
            password='seekerpassword',
            email='seeker@jobtracker.com',
            mobile='9112223334',
            address='Koramangala, Bangalore',
            role='job_seeker'
        )

        # Create sample job notification with all 14 fields
        self.job = JobNotification.objects.create(
            job_title='Senior Python Developer',
            company_name='Tech Giants Inc',
            job_description='Develop high scale Django backend microservices and maintain cloud APIs.',
            job_role='Backend Developer',
            required_skills='Python, Django, PostgreSQL, Docker, REST APIs',
            experience_required='3-5 years',
            job_location='Bangalore',
            employment_type='Full-Time',
            salary_package='₹14,00,000 - ₹18,00,000 / year',
            number_of_openings=3,
            application_deadline=date.today() + timedelta(days=30),
            apply_link='https://careers.techgiants.com/python-dev',
            job_status='Active',
            company_logo='https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=400&q=80',
            posted_by=self.admin_user
        )

    # 1. Models and All 14 Fields Verification
    def test_job_notification_all_14_fields(self):
        job = self.job
        self.assertEqual(job.job_title, 'Senior Python Developer')
        self.assertEqual(job.company_name, 'Tech Giants Inc')
        self.assertTrue('Django' in job.job_description)
        self.assertEqual(job.job_role, 'Backend Developer')
        self.assertTrue('Python' in job.required_skills)
        self.assertEqual(job.experience_required, '3-5 years')
        self.assertEqual(job.job_location, 'Bangalore')
        self.assertEqual(job.employment_type, 'Full-Time')
        self.assertEqual(job.salary_package, '₹14,00,000 - ₹18,00,000 / year')
        self.assertEqual(job.number_of_openings, 3)
        self.assertIsNotNone(job.application_deadline)
        self.assertEqual(job.apply_link, 'https://careers.techgiants.com/python-dev')
        self.assertIsNotNone(job.posted_date)
        self.assertEqual(job.job_status, 'Active')

    # 2. Registration and Authentication
    def test_user_signup_and_signin(self):
        # Register new job seeker
        response = self.client.post(reverse('signup'), {
            'username': 'newcandidate',
            'password': 'pass123',
            'email': 'cand@job.com',
            'mobile': '9876543210',
            'address': 'Pune',
            'role': 'job_seeker'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Customer.objects.filter(username='newcandidate').exists())
        candidate = Customer.objects.get(username='newcandidate')
        self.assertEqual(candidate.role, 'job_seeker')

        # Sign in as candidate
        response = self.client.post(reverse('signin'), {
            'username': 'newcandidate',
            'password': 'pass123'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'newcandidate')

        # Sign in as admin
        response = self.client.post(reverse('signin'), {
            'username': 'admin_test',
            'password': 'adminpassword'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Admin Dashboard')

    # 3. Role-Based Access Control (RBAC)
    def test_rbac_normal_user_blocked_from_admin_urls(self):
        session = self.client.session
        session['username'] = self.job_seeker.username
        session['role'] = self.job_seeker.role
        session['user_id'] = self.job_seeker.id
        session.save()

        # Attempt to access admin dashboard
        res = self.client.get(reverse('admin_home'))
        self.assertEqual(res.status_code, 403)

        # Attempt to access add job page
        res = self.client.get(reverse('open_add_job'))
        self.assertEqual(res.status_code, 403)

        # Attempt to post a job
        res = self.client.post(reverse('add_job'), {
            'job_title': 'Hacker Job',
            'company_name': 'Hacker Co'
        })
        self.assertEqual(res.status_code, 403)

        # Attempt to delete a job
        res = self.client.get(reverse('delete_job', args=[self.job.id]))
        self.assertEqual(res.status_code, 403)

    # 4. Admin CRUD Operations
    def test_admin_add_update_delete_job(self):
        session = self.client.session
        session['username'] = self.admin_user.username
        session['role'] = self.admin_user.role
        session['user_id'] = self.admin_user.id
        session.save()

        # Add new job
        response = self.client.post(reverse('add_job'), {
            'job_title': 'DevOps Cloud Architect',
            'company_name': 'Cloud Corp',
            'job_description': 'Manage Kubernetes clusters and AWS infrastructure.',
            'job_role': 'DevOps Engineer',
            'required_skills': 'AWS, Terraform, Kubernetes',
            'experience_required': '4+ years',
            'job_location': 'Remote',
            'employment_type': 'Full-Time',
            'salary_package': '₹20,00,000 / year',
            'number_of_openings': 2,
            'application_deadline': '2026-12-31',
            'apply_link': 'https://cloudcorp.com/apply',
            'job_status': 'Active',
            'company_logo': 'https://example.com/logo.jpg'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(JobNotification.objects.filter(job_title='DevOps Cloud Architect').exists())

        new_job = JobNotification.objects.get(job_title='DevOps Cloud Architect')

        # Update job
        response = self.client.post(reverse('update_job', args=[new_job.id]), {
            'job_title': 'Lead Cloud Architect',
            'company_name': 'Cloud Corp',
            'job_description': 'Updated description.',
            'job_role': 'Cloud Architect',
            'required_skills': 'AWS, GCP, Terraform',
            'experience_required': '5+ years',
            'job_location': 'Remote',
            'employment_type': 'Full-Time',
            'salary_package': '₹22,00,000 / year',
            'number_of_openings': 3,
            'application_deadline': '2026-12-31',
            'apply_link': 'https://cloudcorp.com/apply',
            'job_status': 'Active',
            'company_logo': 'https://example.com/logo.jpg'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        new_job.refresh_from_db()
        self.assertEqual(new_job.job_title, 'Lead Cloud Architect')

        # Delete job
        response = self.client.get(reverse('delete_job', args=[new_job.id]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(JobNotification.objects.filter(id=new_job.id).exists())

    # 5. User Search and Filtering
    def test_job_search_and_filter(self):
        session = self.client.session
        session['username'] = self.job_seeker.username
        session['role'] = self.job_seeker.role
        session['user_id'] = self.job_seeker.id
        session.save()

        # Search by Title
        res = self.client.get(reverse('job_seeker_home', args=[self.job_seeker.username]), {'q': 'Python'})
        self.assertContains(res, 'Senior Python Developer')

        # Search with non-matching query
        res = self.client.get(reverse('job_seeker_home', args=[self.job_seeker.username]), {'q': 'Astronomer'})
        self.assertNotContains(res, 'Senior Python Developer')

        # Filter by Location
        res = self.client.get(reverse('job_seeker_home', args=[self.job_seeker.username]), {'location': 'Bangalore'})
        self.assertContains(res, 'Senior Python Developer')

        # Filter by Employment Type
        res = self.client.get(reverse('job_seeker_home', args=[self.job_seeker.username]), {'employment_type': 'Full-Time'})
        self.assertContains(res, 'Senior Python Developer')

    def test_arbeitnow_listings_render_and_are_cached(self):
        self.mock_arbeitnow_get.return_value.json.return_value = {
            'data': [{
                'title': 'Remote Python Engineer',
                'company_name': 'Example GmbH',
                'url': 'https://example.com/jobs/python-engineer',
                'location': 'Berlin',
                'tags': ['Python', 'Django'],
                'job_types': ['full_time'],
                'remote': True,
                'created_at': '2026-12-01',
            }]
        }
        session = self.client.session
        session['username'] = self.job_seeker.username
        session['role'] = self.job_seeker.role
        session['user_id'] = self.job_seeker.id
        session.save()

        url = reverse('job_seeker_home', args=[self.job_seeker.username])
        response = self.client.get(url, {'q': 'Python'})
        self.client.get(url, {'q': 'Python'})

        self.assertContains(response, 'Remote Python Engineer')
        self.assertContains(response, 'Example GmbH')
        self.assertContains(response, 'https://example.com/jobs/python-engineer')
        self.assertEqual(self.mock_arbeitnow_get.call_count, 1)

    # 6. Save / Bookmark Jobs and View Saved Jobs
    def test_save_and_view_saved_jobs(self):
        session = self.client.session
        session['username'] = self.job_seeker.username
        session['role'] = self.job_seeker.role
        session['user_id'] = self.job_seeker.id
        session.save()

        # Save job
        res = self.client.get(reverse('save_job', args=[self.job.id, self.job_seeker.username]), follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(SavedJob.objects.filter(user=self.job_seeker, job=self.job).exists())

        # View saved jobs
        res = self.client.get(reverse('saved_jobs', args=[self.job_seeker.username]))
        self.assertContains(res, 'Senior Python Developer')

        # Remove from saved jobs
        saved_entry = SavedJob.objects.get(user=self.job_seeker, job=self.job)
        res = self.client.get(reverse('remove_saved_job', args=[saved_entry.id, self.job_seeker.username]), follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertFalse(SavedJob.objects.filter(id=saved_entry.id).exists())

    # 7. Apply for Jobs and View Application History
    def test_job_application_and_history(self):
        session = self.client.session
        session['username'] = self.job_seeker.username
        session['role'] = self.job_seeker.role
        session['user_id'] = self.job_seeker.id
        session.save()

        # Apply for job
        res = self.client.get(reverse('apply_job', args=[self.job.id, self.job_seeker.username]), follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(JobApplication.objects.filter(user=self.job_seeker, job=self.job).exists())

        # Check application history
        res = self.client.get(reverse('application_history', args=[self.job_seeker.username]))
        self.assertContains(res, 'Senior Python Developer')
        self.assertContains(res, 'Submitted')
