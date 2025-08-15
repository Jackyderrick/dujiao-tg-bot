import logging
import os
import time
from apscheduler.schedulers.background import BackgroundScheduler
from telegram.ext import (
    Updater, CommandHandler, CallbackQueryHandler, MessageHandler, Filters, JobQueue
)

from database import init_db, get_db_connection # 修改导入
from handlers import (
    ASK_QUANTITY,
    ASK_CUSTOM_QUANTITY,
    ASK_EMAIL,
    start,
    query_order,
    start_alipay_purchase,
    handle_quantity_selection,
    handle_custom_quantity,
    handle_email,
    cancel_purchase,
    query_by_order_sn,
    handle_order_sn_query,
    main_menu,
    browse_categories,
    browse_products,
    show_product_detail,
    select_payment_method,
    request_custom_quantity,
    check_payment,
    handle_recharge_amount,
    handle_recharge_callback,
)

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_expired_orders(context):
    """定时检查并处理过期未支付的订单"""
    logger.info("开始检查过期订单...")
    expired_orders = db.get_expired_unpaid_orders()
    
    if expired_orders:
        logger.info(f"发现 {len(expired_orders)} 个过期订单，开始处理...")
        for order in expired_orders:
            order_sn = order['order_sn']
            # 更新订单状态为过期（5）
            if db.update_order_status(order_sn, 5):
                logger.info(f"订单 {order_sn} 已标记为过期")
            time.sleep(0.1)  # 避免数据库压力过大

def main():
    # 在启动时初始化数据库
    init_db()

    # 从环境变量中获取 BOT_TOKEN
    token = os.getenv("BOT_TOKEN")
    if not token:
        logger.error("未找到 BOT_TOKEN 环境变量")
        return

    # 创建 Updater 实例
    updater = Updater(token)
    dp = updater.dispatcher
    
    # 设置定时任务检查过期订单（每5分钟检查一次）
    job_queue = updater.job_queue
    job_queue.run_repeating(check_expired_orders, interval=300, first=10)
    
    # 创建购买流程的 ConversationHandler
    purchase_conversation_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_alipay_purchase, pattern='^alipay_')],
        states={
            ASK_QUANTITY: [CallbackQueryHandler(handle_quantity_selection, pattern='^quantity_')],
            ASK_CUSTOM_QUANTITY: [MessageHandler(Filters.text & ~Filters.command, handle_custom_quantity)],
            ASK_EMAIL: [MessageHandler(Filters.text & ~Filters.command, handle_email)],
        },
        fallbacks=[CommandHandler('cancel', cancel_purchase)],
        per_message=False
    )
    
    # 创建订单查询的 ConversationHandler
    order_query_conversation_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(query_by_order_sn, pattern='^query_by_order_sn$')],
        states={
            ASK_ORDER_SN: [MessageHandler(Filters.text & ~Filters.command, handle_order_sn_query)],
        },
        fallbacks=[CommandHandler('cancel', cancel_purchase)],
        per_message=False
    )
    
    # 注册处理器
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("query", query_order))
    
    # 注册回调处理器
    dp.add_handler(CallbackQueryHandler(main_menu, pattern='^back_main_menu$'))
    dp.add_handler(CallbackQueryHandler(browse_categories, pattern='^browse_products$'))
    dp.add_handler(CallbackQueryHandler(browse_categories, pattern='^back_categories$'))
    dp.add_handler(CallbackQueryHandler(browse_products, pattern='^category_'))
    dp.add_handler(CallbackQueryHandler(browse_products, pattern='^back_products_'))
    dp.add_handler(CallbackQueryHandler(show_product_detail, pattern='^product_'))
    dp.add_handler(CallbackQueryHandler(select_payment_method, pattern='^buy_'))
    dp.add_handler(CallbackQueryHandler(request_custom_quantity, pattern='^custom_quantity_'))
    dp.add_handler(CallbackQueryHandler(check_payment, pattern='^check_payment_'))
    dp.add_handler(CallbackQueryHandler(query_order, pattern='^query_order$'))
    
    # 注册对话处理器
    dp.add_handler(purchase_conversation_handler)
    dp.add_handler(order_query_conversation_handler)
    
    # 启动Bot
    logger.info("Bot 正在启动...")
    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()
