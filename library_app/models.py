from django.db import models
from django.contrib.auth.models import User as AuthUser

# 1. Library User Model

class User(models.Model):

    id = models.AutoField(primary_key=True)

    username = models.CharField(
        max_length=150,
        unique=True
    )

    email = models.EmailField(
        max_length=254,
        blank=True,
        null=True
    )
    password=models.CharField(
        max_length=128,
        default=''
    )
    role = models.CharField(
        max_length=20,
        default='Member'
    )

    address = models.TextField(
        blank=True,
        null=True
    )

    account_status = models.CharField(
        max_length=20,
        default='Active'
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)

    first_name = models.CharField(
        max_length=150,
        blank=True,
        default=''
    )

    last_name = models.CharField(
        max_length=150,
        blank=True,
        default=''
    )

    date_joined = models.DateTimeField()
    last_login = models.DateTimeField(
        blank=True,
        null=True
    )
    


    auth_user = models.OneToOneField(
    AuthUser,
    on_delete=models.DO_NOTHING,
    db_column='auth_user_id',
    null=True,
    blank=True,
    related_name='library_profile'
)
    class Meta:
        db_table = 'library_app_user'
        managed = False

    def __str__(self):
        return self.username


class Member(models.Model):
    member_id = models.AutoField(primary_key=True)
    user_id = models.IntegerField(unique=True)

    first_name = models.CharField(
        max_length=150, blank=True, default=''
    )
    last_name = models.CharField(
        max_length=150, blank=True, default=''
    )
    address = models.TextField(blank=True, null=True)
    email = models.EmailField(max_length=254, blank=True, null=True)
    username = models.CharField(max_length=150)

    account_status = models.CharField(
        max_length=20, default='Active'
    )
    date_joined = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'member'
        managed = False

    def __str__(self):
        return self.username


# 2. Category Model

class Category(models.Model):

    category_id = models.AutoField(primary_key=True)

    category_name = models.CharField(
        max_length=100,
        unique=True
    )

    description = models.TextField(
        blank=True,
        null=True
    )

    class Meta:
        db_table = 'library_app_category'
        managed = False

    def __str__(self):
        return self.category_name


# 3. Book Model

class Book(models.Model):

    book_id = models.AutoField(primary_key=True)

    title = models.CharField(max_length=200)

    author = models.CharField(max_length=150)

    isbn = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        db_column='category_id',
        blank=True,
        null=True,
        related_name='books'
    )

    availability_status = models.CharField(
        max_length=30,
        default='Available'
    )

    copies_available = models.IntegerField(default=1)

    class Meta:
        db_table = 'library_app_book'
        managed = False

    def __str__(self):
        return self.title


# 4. Borrowing Model

class Borrowing(models.Model):

    loan_id = models.AutoField(primary_key=True)

    member = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        db_column='member_id',
        related_name='borrowings'
    )

    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        db_column='book_id',
        related_name='borrowings'
    )

    issue_date = models.DateTimeField()

    expected_return_date = models.DateTimeField()

    actual_return_date = models.DateTimeField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=30,
        default='Issued'
    )

    class Meta:
        db_table = 'library_app_borrowing'
        managed = False

    def __str__(self):
        return f"{self.member.username} borrowed {self.book.title}"

class Fine(models.Model):
    fine_id = models.AutoField(primary_key=True)
    loan = models.OneToOneField(
             Borrowing,
             on_delete=models.DO_NOTHING,
             db_column='loan_id',
             related_name='fine'
    )
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    reason = models.CharField(max_length=255)
    payment_status = models.CharField(max_length=20, default='Unpaid')
    created_at = models.DateTimeField()
    paid_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'library_app_fine'
        managed = False

    def __str__(self):
        return f"Fine #{self.fine_id} - {self.fine_amount}"

# 6. Notification Model

class Notification(models.Model):

    notification_id = models.AutoField(primary_key=True)

    member = models.ForeignKey(
        User,
        on_delete=models.DO_NOTHING,
        db_column='member_id',
        related_name='notifications'
    )

    message = models.CharField(max_length=255)

    created_at = models.DateTimeField()

    is_read = models.BooleanField(default=False)

    class Meta:
        db_table = 'library_app_notification'
        managed = False
        ordering = ['-created_at']

    def __str__(self):
        return self.message