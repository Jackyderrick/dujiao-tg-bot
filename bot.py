from dotenv import load_dotenv
from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, MessageHandler, Filters, JobQueue, ConversationHandler # 添加 ConversationHandler
from apscheduler.schedulers.background import BackgroundScheduler
import logging
import os
import time
from datetime import datetime, timedelta

from handlers import (
    start,
    show_categories,
    show_products,
    show_product_details,
    handle_buy_callback,
    handle_email,
    handle_admin_command,
    alipay_notify,
    query_order,
    handle_order_sn, # <-- 添加导入
    recharge, # <-- 添加导入
    handle_recharge_amount,
    handle_recharge_callback,
)
from database import init_db, get_db_connection

# 定义会话状态
ASK_ORDER_SN, ASK_EMAIL, ASK_RECHARGE_AMOUNT = range(3)

# 配置日志
logging.basicConfig(
    level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_expired_orders(context):
    """
    定时任务，检查并关闭超时的未支付订单
    """
    conn = get_db_connection() # <-- 修正：直接调用 get_db_connection
    if not conn:
        logger.error("Failed to get DB connection for checking expired orders.")
        return
    try:
        cursor = conn.cursor()
        # 找到10分钟前创建且状态为pending的订单
        ten_minutes_ago = datetime.now() - timedelta(minutes=10)
        cursor.execute("UPDATE orders SET status = 'closed' WHERE status = 'pending' AND created_at < %s", (ten_minutes_ago,))
        conn.commit()
        logger.info(f"Closed {cursor.rowcount} expired orders.")
        cursor.close()
    except Exception as e:
        logger.error(f"Error checking expired orders: {e}")
    finally:
        if conn.is_connected():
            conn.close()


def main():
    # 在启动时初始化数据库
    init_db()

    # 从环境变量中获取 BOT_TOKEN
    token = os.getenv("BOT_TOKEN")
    if not token:
        logger.critical("BOT_TOKEN not found in environment variables.")
        return

    updater = Updater(token, use_context=True)
    dispatcher = updater.dispatcher # <-- dispatcher 在这里定义

    # 注册处理器
    dispatcher.add_handler(CommandHandler("start", start))
    dispatcher.add_handler(CommandHandler("admin", handle_admin_command))
    dispatcher.add_handler(CallbackQueryHandler(show_categories, pattern='^show_categories$'))
    
    # 添加查询订单的会话处理器
    query_order_handler = ConversationHandler(
        entry_points=[CommandHandler('query', query_order)],
        states={
            ASK_ORDER_SN: [MessageHandler(Filters.text & ~Filters.command, handle_order_sn)],
        },
        fallbacks=[CommandHandler('start', start)],
    )
    dispatcher.add_handler(query_order_handler) # <-- 将 dispatcher 的调用移到 main 函数内部

    # 添加充值的会話處理器
    recharge_handler = ConversationHandler(
        entry_points=[CommandHandler('recharge', recharge)],
        states={
            ASK_RECHARGE_AMOUNT: [MessageHandler(Filters.text & ~Filters.command, handle_recharge_amount)],
        },
        fallbacks=[CommandHandler('start', start)],
    )
    dispatcher.add_handler(recharge_handler) # <-- 将 dispatcher 的调用移到 main 函数内部

    # 启动定时任务
    scheduler = BackgroundScheduler()
    scheduler.add_job(check_expired_orders, 'interval', minutes=1, context=updater)
    scheduler.start()

    # 启动 Bot
    updater.start_polling()
    logger.info("Bot started polling.")
    updater.idle()

if __name__ == '__main__':
    main()
