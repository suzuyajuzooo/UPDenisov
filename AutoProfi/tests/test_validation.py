import unittest
from unittest.mock import patch
from services import data_service

class ValidationTests(unittest.TestCase):
    def test_order_requires_client(self):
        with self.assertRaisesRegex(ValueError,'client_id'):
            data_service.save_order({'car_id':1,'employee_id':1,'status_code':'NEW','problem_description':'test'})
    def test_order_requires_problem(self):
        with self.assertRaisesRegex(ValueError,'problem_description'):
            data_service.save_order({'client_id':1,'car_id':1,'employee_id':1,'status_code':'NEW'})
    def test_payment_must_be_positive(self):
        with self.assertRaisesRegex(ValueError,'больше нуля'):
            data_service.add_payment({'work_order_id':1,'amount':0,'payment_method':'Карта'})
    @patch('services.data_service.execute',return_value=1)
    def test_payment_insert(self,mock_execute):
        result=data_service.add_payment({'work_order_id':1,'amount':250,'payment_method':'Карта','comment':'Тест'})
        self.assertEqual(result,1);mock_execute.assert_called_once()

if __name__=='__main__':unittest.main()
