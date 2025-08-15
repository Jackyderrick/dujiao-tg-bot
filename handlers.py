import time
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, LabeledPrice
from telegram.ext import CallbackContext
from datetime import datetime, timedelta
import logging
import re # 导入 re 模块

from keyboards import (
    generate_main_menu_keyboard,
    generate_categories_keyboard,
    generate_products_keyboard,
    generate_product_detail_keyboard,
    generate_payment_method_keyboard,
    generate_quantity_keyboard,
    generate_payment_keyboard,
    generate_check_payment_keyboard
)

import database as db
from config import SITE_URL, ADMIN_TELEGRAM_ID
from alipay_sdk import create_f2f_payment, query_payment_status
from io import BytesIO
import qrcode

# 配置日志
logger = logging.getLogger(__name__)

# 会话状态常量
ASK_QUANTITY, ASK_CUSTOM_QUANTITY, ASK_EMAIL, ASK_ORDER_SN = range(4)

# --- 命令处理器 ---
def start(update: Update, context: CallbackContext):
    """处理 /start 命令，显示欢迎信息和主菜单"""
    user = update.effective_user
    welcome_text = (
        f"你好, {user.first_name}！\n\n"
        "欢迎使用自助发卡机器人。\n"
        "你可以通过下方的按钮浏览和购买商品。"
    )
    update.message.reply_text(welcome_text, reply_markup=generate_main_menu_keyboard())

def query_order(update: Update, context: CallbackContext):
    """处理订单查询命令，引导用户输入订单号"""
    if update.callback_query:
        query = update.callback_query
        query.answer()
        query.edit_message_text("请输入你的订单号：")
    else:
        update.message.reply_text("请输入你的订单号：")
    return ASK_ORDER_SN

# --- 回调查询处理器 ---
def main_menu(update: Update, context: CallbackContext):
    """返回主菜单"""
    query = update.callback_query
    query.answer()
    welcome_text = "欢迎回来！请选择一项操作："
    query.edit_message_text(text=welcome_text, reply_markup=generate_main_menu_keyboard())

def browse_categories(update: Update, context: CallbackContext):
    """浏览商品分类"""
    query = update.callback_query
    query.answer()
    categories = db.get_all_categories()
    if not categories:
        query.edit_message_text(
            text="抱歉，现在没有可售的商品分类。", 
            reply_markup=generate_main_menu_keyboard()
        )
        return
    query.edit_message_text(
        text="请选择一个商品分类：", 
        reply_markup=generate_categories_keyboard(categories)
    )

def browse_products(update: Update, context: CallbackContext):
    """根据分类浏览商品"""
    query = update.callback_query
    query.answer()
    data = query.data
    
    # 解析分类ID
    if data.startswith('category_'):
        category_id = int(data.split('_')[1])
    elif data.startswith('back_products_'):
        category_id = int(data.split('_')[2])
    else:
        category_id = context.user_data.get('current_category_id', 0)
    
    products = db.get_products_by_category(category_id)
    
    if not products:
        query.edit_message_text(
            text="该分类下暂时没有商品。", 
            reply_markup=generate_categories_keyboard(db.get_all_categories())
        )
        return
        
    context.user_data['current_category_id'] = category_id
    query.edit_message_text(
        text="请选择您感兴趣的商品：", 
        reply_markup=generate_products_keyboard(products, category_id)
    )

def show_product_detail(update: Update, context: CallbackContext):
    """显示商品详情"""
    query = update.callback_query
    query.answer()
    product_id = int(query.data.split('_')[1])
    product = db.get_product_details(product_id)
    
    if not product:
        query.edit_message_text("抱歉，找不到该商品信息。")
        return
    
    # 保存产品信息以备后用
    context.user_data['product_info'] = product
    text = (
        f"*{product['name']}*\n\n"
        f"价格：¥{product['actual_price']}\n"
        f"库存：{product['stock']}\n\n"
        f"_{product['description']}_"
    )
    current_category_id = context.user_data.get('current_category_id', 0)
    
    query.edit_message_text(
        text=text,
        reply_markup=generate_product_detail_keyboard(
            product_id, current_category_id, product['stock']
        ),
        parse_mode='Markdown'
    )

def select_payment_method(update: Update, context: CallbackContext):
    """选择支付方式"""
    query = update.callback_query
    query.answer()
    product_id = int(query.data.split('_')[1])
    
    # 获取商品信息
    product = db.get_product_details(product_id)
    if not product or product['stock'] <= 0:
        query.edit_message_text("商品已售罄或信息已过期，请重新选择。")
        return
    
    context.user_data['product_info'] = product
    query.edit_message_text(
        text="请选择支付方式：",
        reply_markup=generate_payment_method_keyboard(product_id)
    )

# --- 购买流程处理 ---
def start_alipay_purchase(update: Update, context: CallbackContext):
    """购买流程第一步：选择购买数量"""
    query = update.callback_query
    query.answer()
    
    product = context.user_data.get('product_info')
    if not product or product['stock'] <= 0:
        query.edit_message_text("商品已售罄或信息已过期，请重新选择。")
        return ConversationHandler.END
    
    max_quantity = min(product['stock'], 5)  # 最多显示5个快速选择
    query.edit_message_text(
        text=f"请选择购买数量（库存: {product['stock']}）：",
        reply_markup=generate_quantity_keyboard(product['id'], max_quantity)
    )
    return ASK_QUANTITY

def request_custom_quantity(update: Update, context: CallbackContext):
    """请求用户输入自定义数量"""
    query = update.callback_query
    query.answer()
    product_id = int(query.data.split('_')[1])
    product = db.get_product_details(product_id)
    
    if product:
        query.edit_message_text(f"请输入购买数量（1-{product['stock']}）：")
        return ASK_CUSTOM_QUANTITY
    else:
        query.edit_message_text("商品信息已过期，请重新选择。")
        return ConversationHandler.END

def handle_quantity_selection(update: Update, context: CallbackContext):
    """处理选择的数量"""
    query = update.callback_query
    query.answer()
    
    quantity = int(query.data.split('_')[1])
    context.user_data['purchase_quantity'] = quantity
    
    query.edit_message_text("请输入您的联系邮箱，用于接收订单信息：")
    return ASK_EMAIL

def handle_custom_quantity(update: Update, context: CallbackContext):
    """处理自定义数量输入"""
    quantity_text = update.message.text
    product = context.user_data.get('product_info')
    
    try:
        quantity = int(quantity_text)
        if quantity < 1 or quantity > product['stock']:
            update.message.reply_text(f"数量必须在1-{product['stock']}之间，请重新输入：")
            return ASK_CUSTOM_QUANTITY
            
        context.user_data['purchase_quantity'] = quantity
        update.message.reply_text("请输入您的联系邮箱，用于接收订单信息：")
        return ASK_EMAIL
    except ValueError:
        update.message.reply_text("请输入有效的数字：")
        return ASK_CUSTOM_QUANTITY

def handle_email(update: Update, context: CallbackContext):
    email = update.message.text
    # 使用正则表达式验证邮箱格式
    if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", email):
        update.message.reply_text("邮箱格式不正确，请重新输入。")
        return

    context.user_data['email'] = email
    product_id = context.user_data['product_id']
    product = db.get_product_details(product_id)
    quantity = context.user_data['purchase_quantity']
    total_price = float(product['actual_price']) * quantity
    
    # 创建订单
    order_sn = db.create_order(
        product['id'], 
        email, 
        quantity, 
        total_price,
        payment_method="alipay"
    )
    
    if order_sn:
        # 创建支付宝当面付订单
        try:
            alipay_result = create_f2f_payment(
                order_sn=order_sn,
                total_amount=total_price,
                subject=f"购买{product['name']} x {quantity}"
            )
            
            if 'code' in alipay_result and alipay_result['code'] == '10000' and 'qr_code' in alipay_result:
                # 生成二维码图片
                qr = qrcode.make(alipay_result['qr_code'])
                bio = BytesIO()
                qr.save(bio, format='PNG')
                bio.seek(0)
                
                # 发送二维码
                update.message.reply_photo(
                    photo=bio,
                    caption=(
                        f"订单创建成功！\n\n"
                        f"订单号: `{order_sn}`\n"
                        f"商品: {product['name']} x {quantity}\n"
                        f"总价: ¥{total_price}\n\n"
                        "请使用支付宝扫描上方二维码支付（30分钟内有效）"
                    ),
                    reply_markup=generate_payment_keyboard(order_sn),
                    parse_mode='Markdown'
                )
                
                # 通知管理员有新订单
                if ADMIN_TELEGRAM_ID:
                    context.bot.send_message(
                        chat_id=ADMIN_TELEGRAM_ID,
                        text=f"新订单通知：\n订单号: {order_sn}\n商品: {product['name']} x {quantity}\n金额: ¥{total_price}"
                    )
            else:
                error_msg = alipay_result.get('msg', '创建支付订单失败')
                update.message.reply_text(f"抱歉，创建支付订单失败：{error_msg}")
                logger.error(f"支付宝订单创建失败: {alipay_result}")
                
        except Exception as e:
            update.message.reply_text("抱歉，处理支付时出现错误，请稍后再试。")
            logger.error(f"支付宝支付处理错误: {str(e)}")
    else:
        update.message.reply_text("抱歉，创建订单失败，请稍后再试。")
        
    return ConversationHandler.END

def cancel_purchase(update: Update, context: CallbackContext):
    """取消购买流程"""
    update.message.reply_text("操作已取消。", reply_markup=generate_main_menu_keyboard())
    return ConversationHandler.END

# --- 订单查询处理 ---
def query_by_order_sn(update: Update, context: CallbackContext):
    """通过订单号查询"""
    query = update.callback_query
    query.answer()
    query.edit_message_text("请输入你的订单号：")
    return ASK_ORDER_SN

def handle_order_sn_query(update: Update, context: CallbackContext):
    """处理订单号查询"""
    order_sn = update.message.text.strip()
    status, cards = db.get_order_status_and_cards(order_sn)
    
    if status == "completed":
        card_info_text = "\n".join(cards) if cards else "卡密信息为空，请联系管理员。"
        text = (
            f"🎉 **支付成功！**\n\n"
            f"订单号: `{order_sn}`\n\n"
            f"您的卡密信息如下：\n"
            f"```\n{card_info_text}\n```"
        )
        update.message.reply_text(text, parse_mode='Markdown')
    elif status == "pending":
        text = (
            f"⏳ 订单处理中\n\n"
            f"订单号: `{order_sn}`\n"
            f"状态: 待支付\n\n"
            "请完成支付后再次查询"
        )
        update.message.reply_text(
            text, 
            parse_mode='Markdown', 
            reply_markup=generate_check_payment_keyboard(order_sn)
        )
    elif status == "not_found":
        update.message.reply_text("未找到该订单，请检查订单号是否正确。")
    elif status == "expired":
        update.message.reply_text(f"订单 {order_sn} 已过期，请重新下单。")
    else:
        update.message.reply_text(f"订单 {order_sn} 状态异常，请联系管理员。")
        
    return ConversationHandler.END

# --- 支付状态检查 ---
def check_payment(update: Update, context: CallbackContext):
    """检查订单支付状态"""
    query = update.callback_query
    order_sn = query.data.split('_')[2]
    query.answer("正在查询，请稍候...")
    
    # 先检查本地订单状态
    status, cards = db.get_order_status_and_cards(order_sn)
    
    # 如果本地状态未支付，查询支付宝
    if status == "pending":
        try:
            alipay_result = query_payment_status(order_sn)
            if alipay_result.get('trade_status') == 'TRADE_SUCCESS':
                # 支付成功，更新订单状态
                if db.update_order_status(order_sn, 2):  # 2=已完成
                    status = "completed"
                    # 获取卡密
                    _, cards = db.get_order_status_and_cards(order_sn)
                    
                    # 通知管理员
                    if ADMIN_TELEGRAM_ID:
                        context.bot.send_message(
                            chat_id=ADMIN_TELEGRAM_ID,
                            text=f"订单支付成功：\n订单号: {order_sn}"
                        )
        except Exception as e:
            logger.error(f"查询支付宝支付状态失败: {str(e)}")
    
    if status == "completed":
        card_info_text = "\n".join(cards) if cards else "卡密信息为空，请联系管理员。"
        text = (
            f"🎉 **支付成功！**\n\n"
            f"订单号: `{order_sn}`\n\n"
            f"您的卡密信息如下：\n"
            f"```\n{card_info_text}\n```"
        )
        query.edit_message_text(text, parse_mode='Markdown')
    elif status == "pending":
        query.answer("订单尚未支付，请先完成支付后再查询。", show_alert=True)
    elif status == "not_found":
        query.answer("未找到该订单。", show_alert=True)
    elif status == "expired":
        query.answer("该订单已过期。", show_alert=True)
    else:
        query.answer("查询失败或订单状态异常，请联系管理员。", show_alert=True)
