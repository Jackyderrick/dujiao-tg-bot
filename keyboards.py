from telegram import InlineKeyboardButton, InlineKeyboardMarkup

def generate_main_menu_keyboard():
    """生成主菜单键盘"""
    keyboard = [
        [InlineKeyboardButton("浏览商品", callback_data='browse_products')],
        [InlineKeyboardButton("查询订单", callback_data='query_order')],
        [InlineKeyboardButton("联系客服", url="https://t.me/your_support_username")]
    ]
    return InlineKeyboardMarkup(keyboard)

def generate_categories_keyboard(categories):
    """生成商品分类键盘"""
    keyboard = []
    for category in categories:
        keyboard.append([
            InlineKeyboardButton(
                category['name'], 
                callback_data=f'category_{category["id"]}'
            )
        ])
    keyboard.append([InlineKeyboardButton("返回主页", callback_data='back_main_menu')])
    return InlineKeyboardMarkup(keyboard)

def generate_products_keyboard(products, category_id):
    """生成商品列表键盘"""
    keyboard = []
    for product in products:
        keyboard.append([
            InlineKeyboardButton(
                f"{product['name']} - ¥{product['actual_price']}", 
                callback_data=f'product_{product["id"]}'
            )
        ])
    keyboard.append([
        InlineKeyboardButton("返回分类", callback_data='back_categories')
    ])
    keyboard.append([
        InlineKeyboardButton("返回主页", callback_data='back_main_menu')
    ])
    return InlineKeyboardMarkup(keyboard)

def generate_product_detail_keyboard(product_id, category_id, stock):
    """生成商品详情键盘"""
    keyboard = [
        [InlineKeyboardButton("购买", callback_data=f'buy_{product_id}')],
        [InlineKeyboardButton("返回商品列表", callback_data=f'back_products_{category_id}')],
        [InlineKeyboardButton("返回主页", callback_data='back_main_menu')]
    ]
    return InlineKeyboardMarkup(keyboard)

def generate_payment_method_keyboard(product_id):
    """生成支付方式选择键盘"""
    keyboard = [
        [InlineKeyboardButton("支付宝", callback_data=f'alipay_{product_id}')],
        [InlineKeyboardButton("返回商品详情", callback_data=f'product_{product_id}')],
        [InlineKeyboardButton("返回主页", callback_data='back_main_menu')]
    ]
    return InlineKeyboardMarkup(keyboard)

def generate_quantity_keyboard(product_id, max_quantity):
    """生成数量选择键盘"""
    keyboard = []
    # 生成数量按钮（每行2个）
    for i in range(1, max_quantity + 1):
        if (i - 1) % 2 == 0:
            keyboard.append([])
        keyboard[-1].append(InlineKeyboardButton(str(i), callback_data=f'quantity_{i}'))
    
    # 添加自定义数量选项
    keyboard.append([InlineKeyboardButton("其他数量", callback_data=f'custom_quantity_{product_id}')])
    
    # 添加返回按钮
    keyboard.append([InlineKeyboardButton("取消", callback_data=f'product_{product_id}')])
    
    return InlineKeyboardMarkup(keyboard)

def generate_payment_keyboard(order_sn):
    """生成支付相关键盘（查看支付状态）"""
    keyboard = [
        [InlineKeyboardButton("查询支付状态", callback_data=f'check_payment_{order_sn}')],
        [InlineKeyboardButton("返回主页", callback_data='back_main_menu')]
    ]
    return InlineKeyboardMarkup(keyboard)

def generate_check_payment_keyboard(order_sn):
    """生成检查支付状态的键盘"""
    keyboard = [
        [InlineKeyboardButton("查询支付状态", callback_data=f'check_payment_{order_sn}')],
        [InlineKeyboardButton("返回主页", callback_data='back_main_menu')]
    ]
    return InlineKeyboardMarkup(keyboard)

def generate_order_query_keyboard():
    """生成订单查询方式选择键盘"""
    keyboard = [
        [InlineKeyboardButton("通过订单号查询", callback_data='query_by_order_sn')],
        [InlineKeyboardButton("通过邮箱查询", callback_data='query_by_email')],
        [InlineKeyboardButton("返回主页", callback_data='back_main_menu')]
    ]
    return InlineKeyboardMarkup(keyboard)
    