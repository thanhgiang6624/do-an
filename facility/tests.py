from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from accounts.models import CustomUser
from academic.models import Course, Class
from facility.models import Device, BorrowHistory
import json

class DeviceTransactionTestCase(TestCase):
    def setUp(self):
        # 1. Khởi tạo Client để giả lập Browser
        self.client = Client()

        # 2. Tạo User (Giáo viên) và ép đăng nhập
        self.teacher = CustomUser.objects.create_user(
            username='gv_test', 
            password='password123',
            role='teacher'
        )
        self.client.login(username='gv_test', password='password123')

        # 3. Tạo một Lớp học giả định (Mượn thì phải có lớp)
        self.course = Course.objects.create(code='C01', name='Robotics Basic')
        self.active_class = Class.objects.create(
            class_code='L-TEST-01', 
            course=self.course, 
            status='active'
        )

        # 4. Tạo một Thiết bị sẵn sàng (Ready)
        self.device = Device.objects.create(
            device_code='RB-TEST', 
            name='Robot Test', 
            status='ready'
        )
        
        # 5. URL của API xử lý mượn trả
        # Giả sử trong urls.py bạn đặt tên path là 'manual_device_action'
        self.api_url = '/api/manual_device_action/' 

    def test_borrow_device_success(self):
        """Kịch bản 1: Quét MƯỢN một thiết bị đang rảnh (Ready)"""
        
        payload = {
            'device_code': 'RB-TEST',
            'class_id': self.active_class.id,
            'action_type': 'borrow',
            'note': ''
        }
        
        response = self.client.post(
            self.api_url, 
            data=json.dumps(payload), 
            content_type='application/json'
        )
        
        # Kiểm tra API trả về mã 200 OK
        self.assertEqual(response.status_code, 200)
        
        # Kiểm tra logic DB: Thiết bị phải đổi trạng thái thành 'borrowed'
        self.device.refresh_from_db()
        self.assertEqual(self.device.status, 'borrowed')
        
        # Kiểm tra logic DB: Phải sinh ra 1 dòng lịch sử mượn
        history_count = BorrowHistory.objects.filter(device=self.device, return_date__isnull=True).count()
        self.assertEqual(history_count, 1)

    def test_borrow_device_conflict(self):
        """Kịch bản 2: Quét MƯỢN một thiết bị đang bị người khác giữ (Borrowed)"""
        
        # Cố tình set thiết bị thành 'borrowed' từ trước
        self.device.status = 'borrowed'
        self.device.save()

        payload = {
            'device_code': 'RB-TEST',
            'class_id': self.active_class.id,
            'action_type': 'borrow',
            'note': ''
        }
        
        response = self.client.post(
            self.api_url, 
            data=json.dumps(payload), 
            content_type='application/json'
        )
        
        response_data = response.json()
        
        # Kiểm tra API phải báo lỗi (status: error)
        self.assertEqual(response_data.get('status'), 'error')
        
        # Kiểm tra DB không bị sinh ra lịch sử rác
        history_count = BorrowHistory.objects.count()
        self.assertEqual(history_count, 0)

    def test_return_device_success(self):
        """Kịch bản 3: Quét TRẢ thiết bị đang mượn"""
        
        # 1. Setup trạng thái: Thiết bị đang bị giáo viên này mượn
        self.device.status = 'borrowed'
        self.device.save()
        
        BorrowHistory.objects.create(
            device=self.device,
            user=self.teacher,
            for_class=self.active_class,
            borrow_date=timezone.now()
            # return_date đang để trống (tức là chưa trả)
        )

        # 2. Bắn API hành động Trả
        payload = {
            'device_code': 'RB-TEST',
            'action_type': 'return',
            'note': 'Hơi xước vỏ'
        }
        
        response = self.client.post(
            self.api_url, 
            data=json.dumps(payload), 
            content_type='application/json'
        )
        
        # Kiểm tra kết quả
        self.assertEqual(response.status_code, 200)
        
        # Thiết bị phải quay về 'ready'
        self.device.refresh_from_db()
        self.assertEqual(self.device.status, 'ready')
        
        # Lịch sử mượn phải được cập nhật thời gian trả và ghi chú
        history = BorrowHistory.objects.get(device=self.device)
        self.assertIsNotNone(history.return_date)
        self.assertEqual(history.note, 'Hơi xước vỏ')