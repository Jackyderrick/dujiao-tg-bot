from telegram import InlineKeyboardButton, InlineKeyboardMarkup

def create_main_menu_keyboard():
    """创建主菜单键盘"""
    keyboard = [
        [InlineKeyboardButton("🛒 购买商品", callback_data='show_categories')],
        [InlineKeyboardButton("🔍 查询订单", callback_data='query_order_start')] # Use a unique callback
    ]
    return InlineKeyboardMarkup(keyboard)

def create_categories_keyboard(categories):
    """根据分类列表创建键盘"""
    keyboard = []
    for category in categories:
        keyboard.append([InlineKeyboardButton(category['name'], callback_data=f"category_{category['id']}")])
    keyboard.append([InlineKeyboardButton("« 返回主菜单", callback_data='back_to_main')])
    return InlineKeyboardMarkup(keyboard)

def create_products_keyboard(products, category_id):
    """根据商品列表创建键盘"""
    keyboard = []
    for product in products:
        keyboard.append([InlineKeyboardButton(f"{product['name']} - ¥{product['price']}", callback_data=f"product_{product['id']}")])
    keyboard.append([InlineKeyboardButton("« 返回分类", callback_data='back_to_categories')])
    return InlineKeyboardMarkup(keyboard)

def create_product_details_keyboard(product):
    """为商品详情创建键盘"""
    has_stock = product.get('stock', 0) > 0
    buttons = []
    if has_stock:
        buttons.append(InlineKeyboardButton("💳 立即购买", callback_data=f"buy_{product['id']}"))
    else:
        buttons.append(InlineKeyboardButton("🚫 已售罄", callback_data='sold_out'))
    
    keyboard = [
        buttons,
        [InlineKeyboardButton("« 返回商品列表", callback_data=f"back_to_products:{product['category_id']}")]
    ]
    return InlineKeyboardMarkup(keyboard)

def create_recharge_options_keyboard():
    """创建充值选项键盘"""
    keyboard = [
        [
            InlineKeyboardButton("10元", callback_data='recharge_10'),
            InlineKeyboardButton("50元", callback_data='recharge_50'),
            InlineKeyboardButton("100元", callback_data='recharge_100')
        ],
        [InlineKeyboardButton("« 返回主菜单", callback_data='back_to_main')]
    ]
    return InlineKeyboardMarkup(keyboard)

def create_back_button(destination, category_id=None):
    """创建一个返回按钮"""
    if destination == 'main':
        return InlineKeyboardButton("« 返回主菜单", callback_data='back_to_main')
    elif destination == 'categories':
        return InlineKeyboardButton("« 返回分类", callback_data='back_to_categories')
    elif destination == 'products' and category_id:
        return InlineKeyboardButton("« 返回商品列表", callback_data=f'back_to_products:{category_id}')
    return None # Fallback
