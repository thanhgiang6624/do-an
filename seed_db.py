import os
import django
import random
from datetime import date, timedelta, datetime
from django.utils import timezone
from collections import defaultdict

# --- CẤU HÌNH DJANGO ---
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'teky_crm.settings')
django.setup()

from django.contrib.auth import get_user_model
from academic.models import Course, Student, Class, Enrollment, CourseRegistration, Attendance
from crm.models import Lead

try:
    from facility.models import Device, BorrowLog
    has_facility = True
except ImportError:
    has_facility = False

User = get_user_model()

# --- TỪ ĐIỂN DỮ LIỆU ---
HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý"]
DEM_NAM = ["Văn", "Hữu", "Đức", "Công", "Quang", "Minh", "Xuân", "Ngọc", "Đình", "Hải", "Hoàng", "Nhật", "Quốc", "Thế"]
TEN_NAM = ["Anh", "Bảo", "Bình", "Cường", "Dũng", "Dương", "Đạt", "Duy", "Hải", "Hiếu", "Huy", "Hùng", "Khang", "Khánh", "Khoa", "Kiên", "Lâm", "Long", "Nam", "Phúc", "Quân", "Sơn", "Thành", "Thắng", "Thiện", "Tiến", "Tuấn", "Tùng", "Việt", "Vinh"]
DEM_NU = ["Thị", "Thu", "Ngọc", "Phương", "Minh", "Thanh", "Thúy", "Thảo", "Hồng", "Mai", "Kim", "Bích", "Hoài", "Diễm"]
TEN_NU = ["An", "Anh", "Châu", "Chi", "Diệp", "Dung", "Hà", "Hằng", "Hân", "Hoa", "Huyền", "Hương", "Lan", "Linh", "Ly", "Mai", "My", "Nga", "Ngân", "Nhi", "Nhung", "Oanh", "Quyên", "Quỳnh", "Tâm", "Thảo", "Thu", "Thủy", "Tiên", "Trang", "Trâm", "Trinh", "Tú", "Uyên", "Vân", "Vy", "Yến"]

def get_name():
    gender = random.choice(['M', 'F'])
    ho = random.choice(HO)
    if gender == 'M': return f"{ho} {random.choice(DEM_NAM)} {random.choice(TEN_NAM)}"
    return f"{ho} {random.choice(DEM_NU)} {random.choice(TEN_NU)}"

def get_valid_schedule(grade_group):
    """RÀNG BUỘC PHÂN CHIA LỊCH THEO TUỔI VÀ KHUNG GIỜ HỌC NGHỆ VỤ"""
    day_times = ['09h00-10h30', '10h30-12h00', '14h00-15h30', '15h30-17h00']
    night_times = ['18h00-19h30', '19h30-21h00']
    
    if grade_group == 'mam_non':
        day = random.choice(['T7', 'CN'])
        time = random.choice(day_times)
        return day, time
    
    day = random.choice(['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'])
    if day in ['T7', 'CN']:
        time = random.choice(day_times + night_times)
    else:
        time = random.choice(night_times)
    return day, time

def get_meeting_dates(start_date, end_date, day_code):
    day_map = {'T2': 0, 'T3': 1, 'T4': 2, 'T5': 3, 'T6': 4, 'T7': 5, 'CN': 6}
    target_weekday = day_map[day_code]
    meeting_dates = []
    curr = start_date
    while curr <= end_date:
        if curr.weekday() == target_weekday:
            meeting_dates.append(curr)
        curr += timedelta(days=1)
    return meeting_dates

def clear_data():
    print("🗑️  1. ĐANG TIẾN HÀNH DỌN DẸP HỆ THỐNG TRƯỚC KHI SEED...")
    if has_facility:
        BorrowLog.objects.all().delete()
        Device.objects.all().delete()
    Attendance.objects.all().delete()
    Enrollment.objects.all().delete()
    Class.objects.all().delete()
    CourseRegistration.objects.all().delete()
    Student.objects.all().delete()
    Lead.objects.all().delete()
    Course.objects.all().delete()
    User.objects.filter(is_superuser=False).delete()
    print("✅ Cơ sở dữ liệu sạch bóng.")

def generate_data():
    clear_data()
    
    today_date = date(2026, 6, 11)
    now_tz = timezone.make_aware(datetime(2026, 6, 11, 12, 0, 0))
    
    this_month_start = now_tz.replace(day=1, hour=0, minute=0, second=0)
    last_month_start = (this_month_start - timedelta(days=15)).replace(day=1)

    print(f"\n🚀 2. BẮT ĐẦU SINH DỮ LIỆU LIÊN THÔNG THÁNG {last_month_start.month} VÀ THÁNG {this_month_start.month}...")

    # 1. TẠO NHÂN SỰ
    print("👤 Tạo tài khoản nhân sự hệ thống...")
    sales_users = [User.objects.create_user(username=f"sales0{i}", password="123", role='sales', first_name=get_name()) for i in range(1, 6)]
    teachers = [User.objects.create_user(username=f"teacher0{i}", password="123", role='teacher', first_name=get_name()) for i in range(1, 11)]
    ops_users = [User.objects.create_user(username=f"ops0{i}", password="123", role='facility', first_name=get_name()) for i in range(1, 5)]

    # 2. TẠO KHÓA HỌC
    print("📚 Tạo danh mục khóa học chuẩn hóa...")
    course_list = []
    courses_map = {
        'mam_non': ['Robot Mầm non', 'Scratch Jr', 'Bé làm Game AI'],
        '1-3': ['Scratch Cơ bản', 'Scratch Nâng cao', 'Wedo 2.0 Robotics'],
        '4-6': ['Python Cơ bản', 'Web HTML/CSS', 'EV3 Robotics Kit'],
        '7-9': ['Python Nâng cao', 'C++ Cấu trúc', 'App Inventor', 'Thiết kế Đồ họa 2D'],
        '10-12': ['Trí tuệ nhân tạo AI', 'Khoa học Dữ liệu', 'Lập trình thi đấu HSG', 'Dựng phim Video Editor', 'Tin học MOS']
    }
    for group, names in courses_map.items():
        for idx, name in enumerate(names):
            c = Course.objects.create(
                code=f"{group.upper()}_{idx+1}", name=name, grade_group=group, 
                total_modules=12, sessions_per_module=12
            )
            course_list.append(c)

    # 3. TẠO LEADS 
    print("📈 Tạo 300 Leads cho bộ lọc đối sánh Kanban...")
    all_leads = []
    for i in range(300):
        created_at = last_month_start + timedelta(days=random.randint(0, 27)) if i < 150 else this_month_start + timedelta(days=random.randint(0, 10))
        status = random.choices(['new', 'consulting', 'trial', 'won', 'lost'], weights=[10, 15, 15, 50, 10])[0]
        
        chosen_course = random.choice(course_list)
        day_code, time_slot = get_valid_schedule(chosen_course.grade_group)
        pref_schedule = f"Thứ {day_code.replace('T','')} ({time_slot})" if day_code != 'CN' else f"Chủ Nhật ({time_slot})"

        l = Lead.objects.create(
            parent_name=get_name(), student_name=get_name(), phone=f"09{random.randint(10000000, 99999999)}",
            status=status, assigned_to=random.choice(sales_users), lead_source=random.choice(['facebook', 'website', 'referral', 'event']),
            interested_course=chosen_course.name, preferred_schedule=pref_schedule,
            student_age=random.randint(5, 17), 
            # ĐÃ FIX: Tối thiểu mua 3 HP (36 buổi), tối đa 12 HP (144 buổi) để không bao giờ bị âm số dư khóa học
            modules_bought=random.choice([3, 6, 9, 12]) if status == 'won' else 1
        )
        Lead.objects.filter(id=l.id).update(created_at=created_at)
        all_leads.append(l)

    # 4. TẠO HỌC VIÊN
    print("🎓 Tạo thông tin Học viên & Phiếu đăng ký (1-4 khóa học/HV không trùng lặp)...")
    won_leads = [l for l in all_leads if l.status == 'won']
    for l in won_leads:
        student = Student.objects.create(
            lead=l, full_name=l.student_name, student_code=f"HV{l.id:04d}",
            dob=date(today_date.year - l.student_age, random.randint(1, 12), random.randint(1, 28))
        )
        
        num_courses_to_register = random.randint(1, 4)
        selected_courses = random.sample(course_list, num_courses_to_register)
        
        for idx, course in enumerate(selected_courses):
            # Cố tình để lại một lượng nhỏ phiếu chờ để Demo tính năng ghép lớp
            reg_status = 'waiting' if random.random() < 0.8 else random.choice(['reserved', 'dropped'])
            CourseRegistration.objects.create(
                student=student, course=course, status=reg_status,
                total_sessions=l.modules_bought * 12, remaining_sessions=l.modules_bought * 12
            )

    # 5. THUẬT TOÁN XẾP LỚP
    print("🏫 Thực thi thuật toán điều phối mở lớp & Điểm danh chuẩn lịch thực tế...")
    day_classes_count = {'T2': 0, 'T3': 0, 'T4': 0, 'T5': 0, 'T6': 0, 'T7': 0, 'CN': 0}
    
    course_to_regs = defaultdict(list)
    for reg in CourseRegistration.objects.filter(status='waiting'):
        course_to_regs[reg.course.id].append(reg)
    
    class_counter = 0
    for course_id, regs in course_to_regs.items():
        course_obj = Course.objects.get(id=course_id)
        
        while len(regs) >= 2:
            # ĐÃ FIX: Nâng giới hạn mỗi ngày lên 50 lớp để xử lý triệt để 253 thẻ chờ
            valid_days = [day for day, count in day_classes_count.items() if count < 50]
            if not valid_days: break
            
            chosen_day, time_slot = get_valid_schedule(course_obj.grade_group)
            if chosen_day not in valid_days: continue 
            
            day_classes_count[chosen_day] += 1
            class_counter += 1
            
            # Khởi tạo trạng thái lớp
            if class_counter % 5 == 0:
                status = 'pending' # Khoảng 20% lớp là chờ khai giảng
                start_date = today_date + timedelta(days=random.randint(5, 15))
                starting_module = 1
            elif class_counter % 4 == 0:
                status = 'completed' # Khoảng 20% lớp đã kết thúc
                start_date = today_date - timedelta(weeks=random.randint(15, 24))
                starting_module = random.choice([1, 2])
            else:
                status = 'active' # Còn lại Đang hoạt động
                start_date = today_date - timedelta(weeks=random.randint(2, 12))
                starting_module = random.choice([1, 2, 3, 5])
            
            cls = Class.objects.create(
                course=course_obj, teacher=random.choice(teachers) if status != 'pending' else None, 
                status=status, start_date=start_date, starting_module=starting_module, day_of_week=chosen_day,
                time_slot=time_slot, completed_sessions=0
            )
            
            size = min(len(regs), random.randint(3, 8))
            batch_regs = []
            seen_students = set()
            
            temp_list = list(regs)
            for r in temp_list:
                if r.student.id not in seen_students:
                    seen_students.add(r.student.id)
                    batch_regs.append(r)
                    regs.remove(r) 
                    if len(batch_regs) == size:
                        break
            
            if len(batch_regs) < 2:
                cls.delete()
                day_classes_count[chosen_day] -= 1
                break

            meeting_dates = get_meeting_dates(start_date, today_date, chosen_day) if status != 'pending' else []
            cls.completed_sessions = len(meeting_dates) if status != 'pending' else 0
            cls.save()
            
            for reg in batch_regs:
                Enrollment.objects.get_or_create(student=reg.student, enrolled_class=cls, defaults={'total_sessions': reg.total_sessions})
                reg.status = 'studying' if status == 'active' else ('waiting' if status == 'pending' else 'dropped')
                reg.save()
                
                # Cắt bớt lịch sử điểm danh dựa trên số buổi tối đa của học viên (Tránh việc điểm danh lố gây âm buổi)
                safe_meeting_dates = meeting_dates[:reg.total_sessions]
                for m_date in safe_meeting_dates:
                    Attendance.objects.get_or_create(
                        student=reg.student, for_class=cls, date=m_date,
                        defaults={'status': random.choices(['present', 'absent'], weights=[94, 6])[0], 'note': 'Hệ thống SmartLab AI'}
                    )

    # 6. THIẾT BỊ KHO & LỊCH SỬ MƯỢN TRẢ
    if has_facility:
        print("💻 Tạo danh mục kho Thiết bị & Lịch sử tác vụ mượn trả...")
        device_types = ["Laptop Dell Inspiron", "iPad Gen 9 v2", "Robot EV3 Core Kit", "Kit Wedo 2.0 Lego", "Microbit SmartHome"]
        devices_pool = []
        for name in device_types:
            for j in range(25):
                d = Device.objects.create(name=f"{name} #{j+1:02d}", status='ready')
                devices_pool.append(d)
        
        active_classes_list = list(Class.objects.filter(status='active', teacher__isnull=False))
        for i in range(220):
            if not active_classes_list: break
            borrow_date = last_month_start + timedelta(days=random.randint(0, 27)) if i < 110 else this_month_start + timedelta(days=random.randint(0, 10))
            dev = random.choice(devices_pool)
            cls = random.choice(active_classes_list)
            
            scenario = random.random()
            if scenario < 0.82:
                log = BorrowLog.objects.create(device=dev, borrower=cls.teacher, for_class=cls, status='returned', return_time=borrow_date + timedelta(hours=2))
                BorrowLog.objects.filter(id=log.id).update(borrow_time=borrow_date)
            elif scenario < 0.95:
                if dev.status == 'ready':
                    log = BorrowLog.objects.create(device=dev, borrower=cls.teacher, for_class=cls, status='borrowed')
                    BorrowLog.objects.filter(id=log.id).update(borrow_time=borrow_date)
                    dev.status = 'borrowed'
                    dev.save()
            else:
                dev.status = 'maintenance'
                dev.save()

    print("\n" + "═"*60)
    print("💎 CƠ SỞ DỮ LIỆU ĐÃ ĐƯỢC THIẾT LẬP THÀNH CÔNG!")
    print("═"*60)

if __name__ == '__main__':
    generate_data()