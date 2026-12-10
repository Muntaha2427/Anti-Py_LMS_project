from .auth_views import (
    welcome,
    register,
    user_login,
    user_logout,
)

from .dashboard_views import (
    dashboard,
    admin_dashboard,
    librarian_dashboard,
    member_dashboard,
    staff_entry,
)

from .book_views import (
    book_list,
    add_book,
    edit_book,
    delete_book,
    visitor_book_preview,
)

from .admin_views import (
    category_list,
    category_add,
    category_edit,
    category_delete,
    user_list,
    librarian_add,
    user_update,
    user_detail,
    admin_reports,
)

from .borrowing_views import(
    borrowing_list, issue_book, return_book, member_borrow_book,
) 

from .fine_views import (
    fine_list, mark_fine_paid,
)
from .member_views import (
    member_list,
    member_detail,
    member_history,
    member_fines,
    member_notifications,
)
from .report_views import (librarian_reports,)
from .profile_views import my_profile