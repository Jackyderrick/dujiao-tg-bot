import logging
import re
import os
import hashlib
from datetime import datetime, timedelta
import qrcode
from io import BytesIO

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, LabeledPrice
from telegram.ext import CallbackContext, ConversationHandler

from database import get_db_connection
from keyboards import (
    create_main_menu_keyboard,
    create_categories_keyboard,
    create_products_keyboard,
    create_product_details_keyboard,
    create_back_button,
    create_recharge_options_keyboard
)
from alipay_sdk import get_alipay_client

# Get logger
logger = logging.getLogger(__name__)

# Define conversation states from bot.py
# Make sure these match the definitions in bot.py
ASK_ORDER_SN, ASK_EMAIL, ASK_RECHARGE_AMOUNT = range(3)

# --- Command Handlers ---

def start(update: Update, context: CallbackContext):
    """Sends a welcome message with the main menu."""
    user = update.effective_user
    update.message.reply_html(
        f"你好, {user.mention_html()}! 欢迎使用发卡机器人。",
        reply_markup=create_main_menu_keyboard()
    )

def query_order(update: Update, context: CallbackContext):
    """Asks the user for the order serial number."""
    update.message.reply_text("请输入您要查询的订单号：")
    return ASK_ORDER_SN

def recharge(update: Update, context: CallbackContext):
    """Shows recharge options."""
    update.message.reply_text(
        "请选择充值金额：",
        reply_markup=create_recharge_options_keyboard()
    )
    # This function is the entry point for the recharge conversation
    return ASK_RECHARGE_AMOUNT


# --- Message Handlers & Conversation Steps ---

def handle_order_sn(update: Update, context: CallbackContext):
    order_sn = update.message.text
    conn = get_db_connection()
    if not conn:
        update.message.reply_text("数据库连接失败，请稍后再试。")
        return ConversationHandler.END
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM orders WHERE order_sn = %s", (order_sn,))
        order = cursor.fetchone()
        
        if order:
            if order['status'] == 'pending':
                update.message.reply_text(f"订单 {order_sn} 待支付。")
            elif order['status'] == 'completed':
                cursor.execute("SELECT card.card_info FROM order_items JOIN card ON order_items.card_id = card.id WHERE order_items.order_id = %s", (order['id'],))
                cards = cursor.fetchall()
                card_info = "\n".join([c['card_info'] for c in cards])
                update.message.reply_text(f"订单 {order_sn} 已完成。\n卡密信息：\n{card_info}")
            else:
                update.message.reply_text(f"订单 {order_sn} 状态: {order['status']}。")
        else:
            update.message.reply_text("未找到该订单。")
    except Exception as e:
        logger.error(f"查询订单失败: {e}")
        update.message.reply_text("查询订单时发生错误，请稍后再试。")
    finally:
        cursor.close()
        if conn.is_connected():
            conn.close()

    return ConversationHandler.END

def handle_email(update: Update, context: CallbackContext):
    email = update.message.text
    if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", email):
        update.message.reply_text("邮箱格式不正确，请重新输入。")
        return ASK_EMAIL

    context.user_data['email'] = email
    product_id = context.user_data.get('product_id')
    if not product_id:
        update.message.reply_text("发生错误，找不到商品信息，请重新开始。")
        return ConversationHandler.END

    conn = get_db_connection()
    if not conn:
        update.message.reply_text("数据库连接失败，请稍后再试。")
        return ConversationHandler.END
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cursor.fetchone()

        if not product:
            update.message.reply_text("商品不存在或已下架。")
            return ConversationHandler.END

        # Create order
        order_sn = f"TG{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
        user_id = update.effective_user.id
        
        cursor.execute(
            "INSERT INTO orders (order_sn, user_id, email, amount, status) VALUES (%s, %s, %s, %s, 'pending')",
            (order_sn, user_id, email, product['price'])
        )
        order_id = cursor.lastrowid
        
        cursor.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, 1, %s)",
            (order_id, product_id, product['price'])
        )
        
        conn.commit()

        # Generate Alipay QR code
        alipay = get_alipay_client()
        result = alipay.api_alipay_trade_precreate(
            subject=product['name'],
            out_trade_no=order_sn,
            total_amount=str(product['price'])
        )

        if result.get("code") == "10000":
            qr_code_url = result.get("qr_code")
            qr = qrcode.make(qr_code_url)
            img_buffer = BytesIO()
            qr.save(img_buffer, 'PNG')
            img_buffer.seek(0)
            
            update.message.reply_photo(
                photo=img_buffer,
                caption=f"订单创建成功！\n订单号: {order_sn}\n请使用支付宝扫描二维码支付 {product['price']} 元。\n订单将在10分钟后失效。"
            )
        else:
            update.message.reply_text(f"创建支付订单失败: {result.get('sub_msg')}")

    except Exception as e:
        logger.error(f"处理购买流程失败: {e}")
        update.message.reply_text("处理您的请求时发生错误。")
    finally:
        cursor.close()
        if conn.is_connected():
            conn.close()
            
    return ConversationHandler.END

def handle_recharge_amount(update: Update, context: CallbackContext):
    # This function would handle a custom amount entered by the user
    # For now, we assume amounts are handled by callbacks
    update.message.reply_text("功能开发中。")
    return ConversationHandler.END

# --- Callback Query Handlers ---

def show_categories(update: Update, context: CallbackContext):
    query = update.callback_query
    query.answer()
    conn = get_db_connection()
    if not conn:
        query.edit_message_text("数据库连接失败，请稍后再试。")
        return
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM categories WHERE is_active=1")
        categories = cursor.fetchall()
        keyboard = create_categories_keyboard(categories)
        query.edit_message_text("请选择一个商品分类：", reply_markup=keyboard)
    except Exception as e:
        logger.error(f"Error showing categories: {e}")
        query.edit_message_text("获取分类列表失败，请稍后再试。")
    finally:
        cursor.close()
        if conn.is_connected():
            conn.close()

def show_products(update: Update, context: CallbackContext):
    query = update.callback_query
    category_id = int(query.data.split('_')[1])
    query.answer()
    conn = get_db_connection()
    if not conn:
        query.edit_message_text("数据库连接失败，请稍后再试。")
        return
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE category_id = %s AND is_active=1", (category_id,))
        products = cursor.fetchall()
        keyboard = create_products_keyboard(products, category_id)
        query.edit_message_text("请选择一个商品：", reply_markup=keyboard)
    except Exception as e:
        logger.error(f"Error showing products for category {category_id}: {e}")
        query.edit_message_text("获取商品列表失败，请稍后再试。")
    finally:
        cursor.close()
        if conn.is_connected():
            conn.close()

def show_product_details(update: Update, context: CallbackContext):
    query = update.callback_query
    product_id = int(query.data.split('_')[1])
    query.answer()
    conn = get_db_connection()
    if not conn:
        query.edit_message_text("数据库连接失败，请稍后再试。")
        return
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT p.*, (SELECT COUNT(*) FROM card WHERE product_id = p.id AND is_sold=0) as stock FROM products p WHERE p.id = %s", (product_id,))
        product = cursor.fetchone()
        if product:
            text = f"商品名称: {product['name']}\n" \
                   f"价格: {product['price']} 元\n" \
                   f"库存: {product['stock']}\n" \
                   f"描述: {product['description']}"
            keyboard = create_product_details_keyboard(product)
            query.edit_message_text(text, reply_markup=keyboard)
        else:
            query.edit_message_text("未找到该商品。")
    except Exception as e:
        logger.error(f"Error showing product details for {product_id}: {e}")
        query.edit_message_text("获取商品详情失败，请稍后再试。")
    finally:
        cursor.close()
        if conn.is_connected():
            conn.close()

def handle_buy_callback(update: Update, context: CallbackContext):
    query = update.callback_query
    product_id = int(query.data.split('_')[1])
    context.user_data['product_id'] = product_id
    query.answer()
    query.message.reply_text("请输入您的邮箱地址，用于接收卡密：")
    return ASK_EMAIL

def handle_recharge_callback(update: Update, context: CallbackContext):
    # This would handle the button press for a specific recharge amount
    query = update.callback_query
    amount = float(query.data.split('_')[1])
    query.answer()
    query.edit_message_text(f"您选择了充值 {amount} 元。支付功能开发中。")
    # Here you would generate a payment QR code for the recharge amount
    return ConversationHandler.END

def handle_back_button(update: Update, context: CallbackContext):
    """Handles the back button press."""
    query = update.callback_query
    back_to = query.data.split('_')[1]
    query.answer()

    if back_to == 'main':
        query.edit_message_text(
            "你好! 欢迎使用发卡机器人。",
            reply_markup=create_main_menu_keyboard()
        )
    elif back_to == 'categories':
        show_categories(update, context)
    elif back_to.startswith('products'):
        category_id = int(back_to.split(':')[1])
        # We need to reconstruct the callback query for show_products
        query.data = f"category_{category_id}"
        show_products(update, context)

# --- Admin and Webhook Handlers ---

def handle_admin_command(update: Update, context: CallbackContext):
    user = update.effective_user
    admin_username = os.getenv("ADMIN_USERNAME")
    if user.username == admin_username:
        update.message.reply_text("欢迎，管理员！这里是管理员面板。")
        # Add admin functionalities here
    else:
        update.message.reply_text("您没有权限执行此命令。")

def alipay_notify(request_data):
    """
    Handles Alipay's asynchronous notification.
    This function is not a direct handler for telegram-bot,
    it should be called from a web framework endpoint (e.g., Flask, FastAPI).
    """
    alipay = get_alipay_client()
    signature = request_data.pop("sign")
    
    # Verify signature
    success = alipay.verify(request_data, signature)
    if success and request_data.get("trade_status") in ("TRADE_SUCCESS", "TRADE_FINISHED"):
        order_sn = request_data.get("out_trade_no")
        
        conn = get_db_connection()
        if not conn:
            logger.error(f"Alipay notify: DB connection failed for order {order_sn}")
            return "db_error"
        
        try:
            cursor = conn.cursor(dictionary=True)
            # Check if order exists and is pending
            cursor.execute("SELECT * FROM orders WHERE order_sn = %s AND status = 'pending'", (order_sn,))
            order = cursor.fetchone()

            if order:
                # Update order status
                cursor.execute("UPDATE orders SET status = 'completed' WHERE id = %s", (order['id'],))
                
                # Get product info from order
                cursor.execute("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order['id'],))
                item = cursor.fetchone()
                
                # Get available cards and mark as sold
                cursor.execute("SELECT id, card_info FROM card WHERE product_id = %s AND is_sold = 0 LIMIT %s", (item['product_id'], item['quantity']))
                cards_to_sell = cursor.fetchall()
                
                if len(cards_to_sell) < item['quantity']:
                    logger.error(f"INSUFFICIENT STOCK for order {order_sn}!")
                    # TODO: Handle insufficient stock (e.g., refund)
                    conn.rollback()
                    return "stock_error"

                card_ids = [c['id'] for c in cards_to_sell]
                card_info_str = "\n".join([c['card_info'] for c in cards_to_sell])
                
                # Associate cards with the order item
                for card_id in card_ids:
                    cursor.execute("UPDATE card SET is_sold = 1 WHERE id = %s", (card_id,))
                    cursor.execute("UPDATE order_items SET card_id = %s WHERE order_id = %s", (card_id, order['id'])) # This is simplified, assumes one item type per order

                conn.commit()
                
                # TODO: Send the card info to the user via Telegram
                # This requires a bot instance, which is tricky to get here.
                # A better approach is to have a separate thread/process that checks for completed orders and sends messages.
                logger.info(f"Order {order_sn} completed. Cards: {card_info_str}. User email: {order['email']}")

            else:
                logger.warning(f"Received Alipay notification for a non-pending or non-existent order: {order_sn}")

        except Exception as e:
            conn.rollback()
            logger.error(f"Error processing Alipay notification for {order_sn}: {e}")
            return "process_error"
        finally:
            cursor.close()
            if conn.is_connected():
                conn.close()
        
        return "success"
    else:
        return "failure"
