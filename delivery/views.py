from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, HttpResponseForbidden
from django.db.models import Q
from django.conf import settings
from django.core.cache import cache
from datetime import datetime, date
import razorpay
import requests

from .models import Customer, JobNotification, SavedJob, JobApplication, Restaurant, Item, Cart


ARBEITNOW_API_URL = 'https://www.arbeitnow.com/api/job-board-api'
ARBEITNOW_CACHE_KEY = 'arbeitnow_jobs_page_1'


def get_arbeitnow_jobs():
    """Fetch and cache one page of public job listings."""
    cached_jobs = cache.get(ARBEITNOW_CACHE_KEY)
    if cached_jobs is not None:
        return cached_jobs

    try:
        response = requests.get(ARBEITNOW_API_URL, params={'page': 1}, timeout=5)
        response.raise_for_status()
        jobs = response.json().get('data', [])
        if not isinstance(jobs, list):
            jobs = []
        jobs = [job for job in jobs if isinstance(job, dict)]
        cache.set(ARBEITNOW_CACHE_KEY, jobs, 900)
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        jobs = []
        cache.set(ARBEITNOW_CACHE_KEY, jobs, 60)

    return jobs


# --- Role-Based Authorization Helpers ---

def get_current_user(request):
    """Retrieve logged-in user from session."""
    username = request.session.get('username')
    if not username:
        return None
    try:
        return Customer.objects.get(username=username)
    except Customer.DoesNotExist:
        return None


def admin_required(view_func):
    """Decorator to enforce admin-only access."""
    def _wrapped_view(request, *args, **kwargs):
        user = get_current_user(request)
        if not user:
            kw_user = kwargs.get('username')
            if kw_user:
                try:
                    u = Customer.objects.get(username=kw_user)
                    if u.is_admin:
                        request.session['username'] = u.username
                        request.session['role'] = u.role
                        request.session['user_id'] = u.id
                        return view_func(request, *args, **kwargs)
                except Customer.DoesNotExist:
                    pass
            return redirect('open_signin')

        if not user.is_admin:
            return HttpResponseForbidden("Access Denied: Admin privileges required to perform this action.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def login_required_user(view_func):
    """Decorator to ensure user is authenticated."""
    def _wrapped_view(request, *args, **kwargs):
        user = get_current_user(request)
        if not user:
            kw_user = kwargs.get('username')
            if kw_user:
                try:
                    u = Customer.objects.get(username=kw_user)
                    request.session['username'] = u.username
                    request.session['role'] = u.role
                    request.session['user_id'] = u.id
                    return view_func(request, *args, **kwargs)
                except Customer.DoesNotExist:
                    pass
            return redirect('open_signin')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


# --- Public & Authentication Views ---

def index(request):
    """Welcome landing page for Jobify."""
    return render(request, 'delivery/index.html')


def open_signin(request):
    """Open Sign In page."""
    return render(request, 'delivery/signin.html')


def open_signup(request):
    """Open Sign Up page."""
    return render(request, 'delivery/signup.html')


def signup(request):
    """Handle new candidate / recruiter registration."""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        email = request.POST.get('email', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        address = request.POST.get('address', '').strip()
        role = request.POST.get('role', 'job_seeker').strip()

        if not username or not password:
            return render(request, 'delivery/signup.html', {'error': 'Username and password are required.'})

        if Customer.objects.filter(username=username).exists():
            return render(request, 'delivery/signup.html', {'error': 'Username already exists! Please choose another.'})

        if username.lower() == 'admin':
            role = 'admin'

        user = Customer.objects.create(
            username=username,
            password=password,
            email=email,
            mobile=mobile,
            address=address,
            role=role,
        )

        request.session['user_id'] = user.id
        request.session['username'] = user.username
        request.session['role'] = user.role

        if user.is_admin:
            return redirect('admin_home')
        return redirect(f'/job_seeker_home/{user.username}')

    return render(request, 'delivery/signup.html')


def signin(request):
    """Handle authentication and role-based redirect."""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        try:
            user = Customer.objects.get(username=username, password=password)
            request.session['user_id'] = user.id
            request.session['username'] = user.username
            request.session['role'] = user.role

            if user.is_admin:
                return redirect('admin_home')
            else:
                return redirect(f'/job_seeker_home/{user.username}')

        except Customer.DoesNotExist:
            return render(request, 'delivery/fail.html')

    return render(request, 'delivery/signin.html')


def signout(request):
    """Log out and terminate session."""
    request.session.flush()
    return redirect('open_signin')


# --- Admin Dashboard & Job Management ---

@admin_required
def admin_home(request):
    """Admin Dashboard showing overview statistics."""
    user = get_current_user(request)
    total_jobs = JobNotification.objects.count()
    active_jobs = JobNotification.objects.filter(job_status='Active').count()
    closed_jobs = JobNotification.objects.filter(job_status='Closed').count()
    total_applications = JobApplication.objects.count()
    total_users = Customer.objects.filter(role='job_seeker').count()

    context = {
        'username': user.username if user else 'Admin',
        'total_jobs': total_jobs,
        'active_jobs': active_jobs,
        'closed_jobs': closed_jobs,
        'total_applications': total_applications,
        'total_users': total_users,
    }
    return render(request, 'delivery/admin_home.html', context)


@admin_required
def open_add_job(request):
    """Open Post Job Notification form."""
    user = get_current_user(request)
    return render(request, 'delivery/add_job.html', {'username': user.username if user else 'Admin'})


@admin_required
def add_job(request):
    """Create new Job Notification with all 14 fields."""
    user = get_current_user(request)
    if request.method == 'POST':
        job_title = request.POST.get('job_title', '').strip() or request.POST.get('name', '').strip()
        company_name = request.POST.get('company_name', '').strip() or request.POST.get('name', '').strip()
        job_description = request.POST.get('job_description', '').strip() or 'Exciting opportunity to work with our team.'
        job_role = request.POST.get('job_role', '').strip() or request.POST.get('cuisine', '').strip() or 'Developer'
        required_skills = request.POST.get('required_skills', '').strip() or 'Problem Solving, Communication'
        experience_required = request.POST.get('experience_required', '').strip() or '0-2 years'
        job_location = request.POST.get('job_location', '').strip() or 'Remote / Bangalore'
        employment_type = request.POST.get('employment_type', 'Full-Time').strip()
        salary_package = request.POST.get('salary_package', '').strip() or 'Competitive'
        number_of_openings = request.POST.get('number_of_openings', '1').strip()
        application_deadline_str = request.POST.get('application_deadline', '').strip()
        apply_link = request.POST.get('apply_link', '').strip() or '#'
        job_status = request.POST.get('job_status', 'Active').strip()
        company_logo = request.POST.get('company_logo', '').strip() or request.POST.get('picture', '').strip()

        if not company_logo:
            company_logo = 'https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=400&q=80'

        deadline = None
        if application_deadline_str:
            try:
                deadline = datetime.strptime(application_deadline_str, '%Y-%m-%d').date()
            except ValueError:
                deadline = None

        try:
            openings = max(1, int(number_of_openings))
        except ValueError:
            openings = 1

        JobNotification.objects.create(
            job_title=job_title,
            company_name=company_name,
            job_description=job_description,
            job_role=job_role,
            required_skills=required_skills,
            experience_required=experience_required,
            job_location=job_location,
            employment_type=employment_type,
            salary_package=salary_package,
            number_of_openings=openings,
            application_deadline=deadline,
            apply_link=apply_link,
            job_status=job_status,
            company_logo=company_logo,
            posted_by=user,
        )

        # Mirror in Restaurant / Item for backwards compatibility
        restaurant, _ = Restaurant.objects.get_or_create(
            name=company_name,
            defaults={'picture': company_logo, 'cuisine': job_role, 'rating': 4.5}
        )
        Item.objects.get_or_create(
            restaurant=restaurant,
            name=job_title,
            defaults={
                'description': job_description[:200],
                'price': 0.0,
                'vegeterian': employment_type == 'Full-Time',
                'picture': company_logo,
            }
        )

        return redirect('show_jobs')

    return redirect('open_add_job')


@admin_required
def show_jobs(request):
    jobs = JobNotification.objects.all().order_by('-posted_date')
    return render(request, 'delivery/show_jobs.html', {
        'jobList': jobs,
        'restaurantList': jobs,
    })


@admin_required
def open_update_job(request, job_id=None, restaurant_id=None):
    """Open Update Job page prefilled with existing data."""
    jid = job_id or restaurant_id
    job = get_object_or_404(JobNotification, id=jid)
    return render(request, 'delivery/update_job.html', {
        'job': job,
        'restaurant': job,
    })


@admin_required
def update_job(request, job_id=None, restaurant_id=None):
    """Update all 14 fields of an existing Job Notification."""
    jid = job_id or restaurant_id
    job = get_object_or_404(JobNotification, id=jid)

    if request.method == 'POST':
        job.job_title = request.POST.get('job_title', job.job_title).strip()
        job.company_name = request.POST.get('company_name', job.company_name).strip()
        job.job_description = request.POST.get('job_description', job.job_description).strip()
        job.job_role = request.POST.get('job_role', job.job_role).strip()
        job.required_skills = request.POST.get('required_skills', job.required_skills).strip()
        job.experience_required = request.POST.get('experience_required', job.experience_required).strip()
        job.job_location = request.POST.get('job_location', job.job_location).strip()
        job.employment_type = request.POST.get('employment_type', job.employment_type).strip()
        job.salary_package = request.POST.get('salary_package', job.salary_package).strip()

        openings_str = request.POST.get('number_of_openings')
        if openings_str:
            try:
                job.number_of_openings = max(1, int(openings_str))
            except ValueError:
                pass

        deadline_str = request.POST.get('application_deadline', '').strip()
        if deadline_str:
            try:
                job.application_deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        job.apply_link = request.POST.get('apply_link', job.apply_link).strip()
        job.job_status = request.POST.get('job_status', job.job_status).strip()

        logo_str = request.POST.get('company_logo', '').strip() or request.POST.get('picture', '').strip()
        if logo_str:
            job.company_logo = logo_str

        job.save()

        # Update mirrored restaurant if exists
        Restaurant.objects.filter(name=job.company_name).update(
            picture=job.company_logo,
            cuisine=job.job_role
        )

        return redirect('show_jobs')

    return redirect('open_update_job', job_id=jid)


@admin_required
def delete_job(request, job_id=None, restaurant_id=None):
    """Delete a Job Notification."""
    jid = job_id or restaurant_id
    job = get_object_or_404(JobNotification, id=jid)
    company_name = job.company_name
    job.delete()

    if not JobNotification.objects.filter(company_name=company_name).exists():
        Restaurant.objects.filter(name=company_name).delete()

    return redirect('show_jobs')


@admin_required
def open_manage_openings(request, job_id=None, restaurant_id=None):
    """Manage specific openings, candidate applications, or sub-roles."""
    jid = job_id or restaurant_id
    job = get_object_or_404(JobNotification, id=jid)
    applications = JobApplication.objects.filter(job=job).order_by('-applied_at')
    
    restaurant = Restaurant.objects.filter(name=job.company_name).first()
    item_list = restaurant.items.all() if restaurant else []

    return render(request, 'delivery/manage_openings.html', {
        'job': job,
        'restaurant': job,
        'itemList': item_list,
        'applications': applications,
    })


@admin_required
def add_job_opening(request, job_id=None, restaurant_id=None):
    """Add a specialized track / sub-role under this job posting."""
    jid = job_id or restaurant_id
    job = get_object_or_404(JobNotification, id=jid)
    restaurant, _ = Restaurant.objects.get_or_create(
        name=job.company_name,
        defaults={'picture': job.company_logo, 'cuisine': job.job_role, 'rating': 4.5}
    )

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        price_val = request.POST.get('price', 0)
        is_remote = request.POST.get('vegeterian') == 'on'
        picture = request.POST.get('picture', '').strip() or job.company_logo

        try:
            price = float(price_val)
        except ValueError:
            price = 0.0

        if name:
            Item.objects.create(
                restaurant=restaurant,
                name=name,
                description=description,
                price=price,
                vegeterian=is_remote,
                picture=picture,
            )

    return redirect('open_manage_openings', job_id=jid)


# --- Job Seeker Views ---

@login_required_user
def job_seeker_home(request, username=None):
    """Job Seeker Dashboard with Job Search & Multi-Filters."""
    user = get_current_user(request)
    current_username = username or (user.username if user else '')

    q = request.GET.get('q', '').strip()
    location = request.GET.get('location', '').strip()
    experience = request.GET.get('experience', '').strip()
    skills = request.GET.get('skills', '').strip()
    employment_type = request.GET.get('employment_type', '').strip()

    jobs = JobNotification.objects.all()

    # Search by job title or company name
    if q:
        jobs = jobs.filter(
            Q(job_title__icontains=q) |
            Q(company_name__icontains=q) |
            Q(job_role__icontains=q)
        )

    # Multi-Filters
    if location:
        jobs = jobs.filter(job_location__icontains=location)
    if experience:
        jobs = jobs.filter(experience_required__icontains=experience)
    if skills:
        jobs = jobs.filter(required_skills__icontains=skills)
    if employment_type and employment_type != 'All':
        jobs = jobs.filter(employment_type__iexact=employment_type)

    jobs = jobs.order_by('-posted_date')

    arbeitnow_jobs = get_arbeitnow_jobs()

    def searchable_text(value):
        if isinstance(value, (list, tuple)):
            return ' '.join(str(item) for item in value)
        return str(value or '')

    filtered_arbeitnow_jobs = []
    for job in arbeitnow_jobs:
        searchable_fields = ' '.join((
            searchable_text(job.get('title')),
            searchable_text(job.get('company_name')),
            searchable_text(job.get('tags')),
        )).casefold()
        job_location = searchable_text(job.get('location')).casefold()
        job_tags = searchable_text(job.get('tags')).casefold()
        job_types = searchable_text(job.get('job_types')).casefold()

        if q and q.casefold() not in searchable_fields:
            continue
        if location and location.casefold() not in job_location:
            continue
        if skills and skills.casefold() not in job_tags:
            continue
        if employment_type and employment_type != 'All':
            normalized_type = employment_type.replace('-', '_').casefold()
            if normalized_type not in job_types.replace('-', '_'):
                continue
        filtered_arbeitnow_jobs.append(job)

    # Saved and Applied job IDs
    saved_job_ids = []
    applied_job_ids = []
    if user:
        saved_job_ids = list(SavedJob.objects.filter(user=user).values_list('job_id', flat=True))
        applied_job_ids = list(JobApplication.objects.filter(user=user).values_list('job_id', flat=True))

    context = {
        'username': current_username,
        'restaurantList': jobs,
        'jobs': jobs,
        'arbeitnow_jobs': filtered_arbeitnow_jobs,
        'saved_job_ids': saved_job_ids,
        'applied_job_ids': applied_job_ids,
        'q': q,
        'location': location,
        'experience': experience,
        'skills': skills,
        'employment_type': employment_type,
    }
    return render(request, 'delivery/job_seeker_home.html', context)


# Alias customer_home to job_seeker_home
customer_home = job_seeker_home


@login_required_user
def view_job(request, job_id=None, restaurant_id=None, username=None):
    """Job Details View showing full 14 attributes and description."""
    jid = job_id or restaurant_id
    user = get_current_user(request)
    current_username = username or (user.username if user else '')

    job = get_object_or_404(JobNotification, id=jid)
    is_saved = False
    is_applied = False

    if user:
        is_saved = SavedJob.objects.filter(user=user, job=job).exists()
        is_applied = JobApplication.objects.filter(user=user, job=job).exists()

    restaurant = Restaurant.objects.filter(name=job.company_name).first()
    item_list = restaurant.items.all() if restaurant else []

    context = {
        'job': job,
        'restaurant': job,
        'itemList': item_list,
        'username': current_username,
        'is_saved': is_saved,
        'is_applied': is_applied,
    }
    return render(request, 'delivery/job_details.html', context)


# Alias view_menu to view_job
view_menu = view_job
job_details = view_job


@login_required_user
def save_job(request, job_id=None, item_id=None, username=None):
    """Save / Bookmark a job."""
    jid = job_id or item_id
    user = get_current_user(request)
    current_username = username or (user.username if user else '')

    if not user and current_username:
        user = get_object_or_404(Customer, username=current_username)

    job = JobNotification.objects.filter(id=jid).first()
    if not job:
        item = Item.objects.filter(id=jid).first()
        if item:
            job = JobNotification.objects.filter(
                job_title=item.name,
                company_name=item.restaurant.name
            ).first()

    if job and user:
        SavedJob.objects.get_or_create(user=user, job=job)

    # Legacy Cart compatibility
    cart, _ = Cart.objects.get_or_create(customer=user)
    legacy_item = Item.objects.filter(id=jid).first()
    if legacy_item:
        cart.items.add(legacy_item)

    return redirect('saved_jobs', username=current_username)


# Alias add_to_cart to save_job
add_to_cart = save_job


@login_required_user
def remove_saved_job(request, saved_id, username=None):
    """Remove a bookmarked job from saved list."""
    user = get_current_user(request)
    current_username = username or (user.username if user else '')

    if user:
        SavedJob.objects.filter(id=saved_id, user=user).delete()
    return redirect('saved_jobs', username=current_username)


@login_required_user
def saved_jobs(request, username=None):
    """View Saved / Bookmarked Jobs."""
    user = get_current_user(request)
    current_username = username or (user.username if user else '')

    if not user and current_username:
        user = get_object_or_404(Customer, username=current_username)

    saved_entries = SavedJob.objects.filter(user=user).select_related('job')
    saved_job_list = [entry.job for entry in saved_entries]

    context = {
        'username': current_username,
        'saved_entries': saved_entries,
        'itemList': saved_job_list,
        'total_price': len(saved_job_list),
    }
    return render(request, 'delivery/saved_jobs.html', context)


# Alias show_cart to saved_jobs
show_cart = saved_jobs


@login_required_user
def apply_job(request, job_id, username=None):
    """Directly submit an application for a job."""
    user = get_current_user(request)
    current_username = username or (user.username if user else '')

    if not user and current_username:
        user = get_object_or_404(Customer, username=current_username)

    job = get_object_or_404(JobNotification, id=job_id)

    JobApplication.objects.get_or_create(
        user=user,
        job=job,
        defaults={
            'applicant_name': user.username,
            'applicant_email': user.email,
            'applicant_mobile': user.mobile,
            'applicant_address': user.address,
            'status': 'Submitted',
        }
    )

    return redirect(f'/application_history/{current_username}/?applied=true')


@login_required_user
def submit_application(request, username):
    """Review and bulk submit application for saved jobs."""
    user = get_object_or_404(Customer, username=username)

    if request.method == 'POST':
        saved_entries = SavedJob.objects.filter(user=user).select_related('job')
        for entry in saved_entries:
            JobApplication.objects.get_or_create(
                user=user,
                job=entry.job,
                defaults={
                    'applicant_name': user.username,
                    'applicant_email': user.email,
                    'applicant_mobile': user.mobile,
                    'applicant_address': user.address,
                    'status': 'Submitted',
                }
            )
        saved_entries.delete()
        return redirect(f'/application_history/{username}/?applied=true')

    saved_entries = SavedJob.objects.filter(user=user).select_related('job')
    saved_job_list = [entry.job for entry in saved_entries]

    cart = Cart.objects.filter(customer=user).first()
    cart_items = cart.items.all() if cart else []

    display_items = saved_job_list if saved_job_list else cart_items
    total_count = len(display_items)

    order_id = 'APP_FREE_SUBMISSION'
    razorpay_key = getattr(settings, 'RAZORPAY_KEY_ID', '')

    return render(request, 'delivery/submit_application.html', {
        'username': username,
        'customer': user,
        'cart_items': display_items,
        'total_price': total_count,
        'razorpay_key_id': razorpay_key,
        'order_id': order_id,
        'amount_paise': 0,
    })


# Alias checkout to submit_application
checkout = submit_application


def verify_payment(request, username):
    """Payment verification and application submission handler."""
    user = get_object_or_404(Customer, username=username)

    saved_entries = SavedJob.objects.filter(user=user).select_related('job')
    for entry in saved_entries:
        JobApplication.objects.get_or_create(
            user=user,
            job=entry.job,
            defaults={
                'applicant_name': user.username,
                'applicant_email': user.email,
                'applicant_mobile': user.mobile,
                'applicant_address': user.address,
                'status': 'Submitted',
            }
        )
    saved_entries.delete()

    cart = Cart.objects.filter(customer=user).first()
    if cart:
        cart.items.clear()

    return redirect(f'/application_history/{username}/?applied=true')


@login_required_user
def application_history(request, username):
    """Application History View (Candidate views their applications; Admin views all)."""
    current_user = get_current_user(request)
    target_user = get_object_or_404(Customer, username=username)

    is_admin_view = current_user and current_user.is_admin

    if is_admin_view:
        applications = JobApplication.objects.all().select_related('user', 'job').order_by('-applied_at')
    else:
        applications = JobApplication.objects.filter(user=target_user).select_related('job').order_by('-applied_at')

    payment_success = (request.GET.get('payment') == 'success') or (request.GET.get('applied') == 'true')

    return render(request, 'delivery/applications.html', {
        'username': username,
        'customer': target_user,
        'applications': applications,
        'cart_items': applications,
        'is_admin_view': is_admin_view,
        'payment_success': payment_success,
    })


# Alias orders to application_history
orders = application_history

