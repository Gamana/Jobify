from django.db import models

class Customer(models.Model):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('job_seeker', 'Job Seeker'),
    )
    username = models.CharField(max_length=50, unique=True)
    password = models.CharField(max_length=128)
    email = models.CharField(max_length=100)
    mobile = models.CharField(max_length=20)
    address = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='job_seeker')

    def __str__(self):
        return f"{self.username} ({self.role})"

    @property
    def is_admin(self):
        return self.role == 'admin' or self.username == 'admin'

# Model alias
User = Customer


class JobNotification(models.Model):
    EMPLOYMENT_TYPES = (
        ('Full-Time', 'Full-Time'),
        ('Part-Time', 'Part-Time'),
        ('Internship', 'Internship'),
    )
    STATUS_CHOICES = (
        ('Active', 'Active'),
        ('Closed', 'Closed'),
    )

    job_title = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200)
    job_description = models.TextField()
    job_role = models.CharField(max_length=150)
    required_skills = models.CharField(max_length=300)
    experience_required = models.CharField(max_length=100)
    job_location = models.CharField(max_length=150)
    employment_type = models.CharField(max_length=50, choices=EMPLOYMENT_TYPES, default='Full-Time')
    salary_package = models.CharField(max_length=100)
    number_of_openings = models.PositiveIntegerField(default=1)
    application_deadline = models.DateField(null=True, blank=True)
    apply_link = models.URLField(max_length=500, blank=True, default='')
    posted_date = models.DateTimeField(auto_now_add=True)
    job_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')
    company_logo = models.URLField(max_length=500, blank=True, default='https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=400&q=80')
    posted_by = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True, related_name='posted_jobs')

    class Meta:
        ordering = ['-posted_date']

    def __str__(self):
        return f"{self.job_title} at {self.company_name}"

# Model alias
Job = JobNotification


class SavedJob(models.Model):
    user = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='saved_jobs')
    job = models.ForeignKey(JobNotification, on_delete=models.CASCADE, related_name='saved_by_users')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'job')
        ordering = ['-saved_at']

    def __str__(self):
        return f"{self.user.username} saved {self.job.job_title}"

SavedJobs = SavedJob


class JobApplication(models.Model):
    STATUS_CHOICES = (
        ('Submitted', 'Submitted'),
        ('Under Review', 'Under Review'),
        ('Shortlisted', 'Shortlisted'),
        ('Rejected', 'Rejected'),
    )
    user = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='job_applications')
    job = models.ForeignKey(JobNotification, on_delete=models.CASCADE, related_name='applications')
    applied_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='Submitted')
    applicant_name = models.CharField(max_length=100, blank=True)
    applicant_email = models.CharField(max_length=100, blank=True)
    applicant_mobile = models.CharField(max_length=20, blank=True)
    applicant_address = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.user.username} applied to {self.job.job_title}"

JobApplications = JobApplication


# Legacy models preserved for database integrity and backward compatibility
class Restaurant(models.Model):
    name = models.CharField(max_length=100)
    picture = models.URLField(max_length=500, default='https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=400&q=80')
    cuisine = models.CharField(max_length=200)
    rating = models.FloatField(default=4.0)

    def __str__(self):
        return self.name

Company = Restaurant


class Item(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=500)
    price = models.FloatField(default=0.0)
    vegeterian = models.BooleanField(default=False)
    picture = models.URLField(max_length=500, default='https://images.unsplash.com/photo-1521737711867-e3b97375f902?auto=format&fit=crop&w=400&q=80')

    def __str__(self):
        return self.name


class Cart(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="cart")
    items = models.ManyToManyField("Item", related_name="carts", blank=True)

    def total_price(self):
        return sum(item.price for item in self.items.all())
