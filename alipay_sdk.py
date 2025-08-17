# 支付宝支付相关工具类
# 文件名使用alipay_sdk.py以避免与官方库冲突

from alipay import AliPay
from alipay.utils import SignType
from config import (
    ALIPAY_APP_ID,
    ALIPAY_PRIVATE_KEY,
    ALIPAY_PUBLIC_KEY,
    ALIPAY_NOTIFY_URL
)
import logging
import os
from alipay.aop.api.AlipayClientConfig import AlipayClientConfig
from alipay.aop.api.DefaultAlipayClient import DefaultAlipayClient
from logging import getLogger

# 配置日志
logger = logging.getLogger(__name__)

def create_alipay_instance():
    """
    创建支付宝SDK实例
    
    返回:
        AliPay: 支付宝SDK实例对象
    """
    try:
        # 验证必要配置是否存在
        if not all([ALIPAY_APP_ID, ALIPAY_PRIVATE_KEY, ALIPAY_PUBLIC_KEY]):
            raise ValueError("支付宝配置不完整，请检查APP_ID、私钥和公钥")
            
        return AliPay(
            appid=ALIPAY_APP_ID,
            app_notify_url=ALIPAY_NOTIFY_URL,
            app_private_key_string=ALIPAY_PRIVATE_KEY,
            alipay_public_key_string=ALIPAY_PUBLIC_KEY,
            sign_type=SignType.RSA2  # 使用RSA2加密方式，更安全
        )
    except Exception as e:
        logger.error(f"创建支付宝实例失败: {str(e)}")
        raise  # 抛出异常以便上层处理

def create_f2f_payment(order_sn, total_amount, subject):
    """
    创建支付宝当面付订单（生成二维码）
    
    参数:
        order_sn (str): 商户订单号
        total_amount (float): 订单总金额
        subject (str): 订单标题
        
    返回:
        dict: 支付宝返回的结果字典，包含二维码信息或错误信息
    """
    try:
        # 验证参数
        if not order_sn or total_amount <= 0 or not subject:
            return {"code": "400", "msg": "订单参数无效"}
            
        alipay = create_alipay_instance()
        
        # 调用支付宝当面付接口
        result = alipay.api_alipay_trade_precreate(
            out_trade_no=order_sn,
            total_amount=float(total_amount),  # 确保是浮点型
            subject=subject[:128],  # 支付宝标题最大长度限制
            timeout_express="30m"  # 30分钟过期
        )
        
        logger.info(f"创建当面付订单 {order_sn} 结果: {result}")
        return result
        
    except Exception as e:
        error_msg = f"创建支付宝订单失败: {str(e)}"
        logger.error(error_msg)
        return {"code": "500", "msg": error_msg}

def query_payment_status(order_sn):
    """
    查询支付宝订单支付状态
    
    参数:
        order_sn (str): 商户订单号
        
    返回:
        dict: 支付宝返回的结果字典，包含支付状态信息
    """
    try:
        if not order_sn:
            return {"code": "400", "msg": "订单号不能为空"}
            
        alipay = create_alipay_instance()
        
        # 调用支付宝查询接口
        result = alipay.api_alipay_trade_query(
            out_trade_no=order_sn
        )
        
        logger.info(f"查询订单 {order_sn} 支付状态结果: {result}")
        return result
        
    except Exception as e:
        error_msg = f"查询支付宝支付状态失败: {str(e)}"
        logger.error(error_msg)
        return {"code": "500", "msg": error_msg}

def verify_payment_notify(data):
    """
    验证支付宝异步通知的签名
    
    参数:
        data (dict): 支付宝通知的参数字典
        
    返回:
        bool: 签名验证是否通过
    """
    try:
        alipay = create_alipay_instance()
        return alipay.verify(data)
    except Exception as e:
        logger.error(f"验证支付宝通知签名失败: {str(e)}")
        return False

def get_alipay_client():
    """
    创建并返回一个配置好的支付宝客户端实例
    """
    # 读取环境变量
    app_id = os.getenv("ALIPAY_APP_ID")
    app_private_key_path = os.getenv("ALIPAY_APP_PRIVATE_KEY_PATH")
    alipay_public_key_path = os.getenv("ALIPAY_ALIPAY_PUBLIC_KEY_PATH")

    if not all([app_id, app_private_key_path, alipay_public_key_path]):
        logger.error("Alipay configuration is missing from environment variables.")
        return None

    # 读取密钥文件内容
    try:
        with open(app_private_key_path, 'r') as f:
            app_private_key = f.read()
        with open(alipay_public_key_path, 'r') as f:
            alipay_public_key = f.read()
    except FileNotFoundError as e:
        logger.error(f"Alipay key file not found: {e}")
        return None

    # 配置客户端
    alipay_client_config = AlipayClientConfig()
    alipay_client_config.server_url = "https://openapi.alipay.com/gateway.do"
    alipay_client_config.app_id = app_id
    alipay_client_config.app_private_key = app_private_key
    alipay_client_config.alipay_public_key = alipay_public_key

    # 创建客户端
    client = DefaultAlipayClient(alipay_client_config=alipay_client_config, logger=logger)
    
    return client
