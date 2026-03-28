import logging
import random
import string
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
import asyncio

# ============================================================
#              НАСТРОЙКИ — ЗАПОЛНИ ЭТО
# ============================================================

BOT_TOKEN = "8672629570:AAGUN5-Te46scEvwDdEOT7VuxvzR0Cs5t_w"

# ID администраторов (можно добавлять сколько угодно)
# Узнать свой ID можно у @userinfobot
ADMIN_IDS = [
    8497072269,
    8252250801 # замени на свой Telegram ID
]

# Контакты поддержки — добавляй сколько угодно
SUPPORT_CONTACTS = [
    "@JonnyHowlService",
    "@nftobi",
]

# Контакт гаранта (для gift-сделок)
GUARANTOR_CONTACT = "@nftobi"

# Реквизиты для валют
REQUISITES = {
    "RUB":   "Карта: ",
    "USDT":  "USDT (TRC-20) кошелёк CryptoBot: @CryptoBot -> @your_cryptobot_username",
    "TON":   "TON кошелёк: UQxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "STARS": "Telegram Stars — аккаунт: @JonnyHowlService",
}

# Ссылка на статью "О нас" в Telegraph
ABOUT_URL = "https://telegra.ph/your-article"

# Username бота (без @) — для генерации ссылок на сделки
BOT_USERNAME = "JonnyServiceRuBot"

# ============================================================

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

deals_db: dict = {}
fake_stats: dict = {"success": 0, "fail": 0}


class Deal(StatesGroup):
    amount = State()
    item = State()
    requisites = State()

DealStates = Deal  # совместимость со старым кодом в файле


def gen_deal_id() -> str:
    _id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return _id if _id not in deals_db else gen_deal_id()

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

CE = {"RUB": "RUB", "USDT": "USDT", "TON": "TON", "STARS": "STARS"}

# ─────────────────────────────────────────────
#  КЛАВИАТУРЫ
# ─────────────────────────────────────────────

def kb_main(user_id: int = 0):
    rows = [
        [InlineKeyboardButton(text="🤝 Создать сделку", callback_data="create_deal")],
        [
            InlineKeyboardButton(text="📋 Мои сделки", callback_data="my_deals"),
            InlineKeyboardButton(text="🆘 Поддержка",  callback_data="support"),
        ],
        [InlineKeyboardButton(text="ℹ️ О нас", callback_data="about")],
    ]
    if is_admin(user_id):
        rows.append([InlineKeyboardButton(text="⚙️ Админ панель", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def kb_back(to: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад", callback_data=to)]
    ])

WELCOME_TEXT = (
    "💎 Добро пожаловать в гарант-сервис <b>Jonny Howl</b>!\n\n"
    "🛡 Мы обеспечиваем безопасные сделки между покупателем и продавцом.\n\n"
    "✨ <b>Наши преимущества:</b>\n"
    "💠 Защита обеих сторон\n"
    "💠 Поддержка 24/7\n"
    "💠 Быстрое проведение сделок\n"
    "💠 Несколько валют: RUB, USDT, TON, Stars\n\n"
    "👇 Выберите нужный раздел:"
)

# ─────────────────────────────────────────────
#  /start
# ─────────────────────────────────────────────

@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("deal_"):
        deal_id = args[1][5:]
        deal = deals_db.get(deal_id)
        if not deal:
            await message.answer("❌ Сделка не найдена.")
            return
        ce = {"RUB": "₽", "USDT": "💵", "TON": "💎", "STARS": "⭐"}.get(deal["currency"], "")
        await message.answer(
            f"🔖 <b>Сделка #{deal_id}</b>\n\n"
            f"📦 Товар: {deal['item']}\n"
            f"💰 Сумма: {deal['amount']} {ce} {deal['currency']}\n"
            f"📌 Статус: {deal['status']}",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")]
            ])
        )
        return
    await message.answer(WELCOME_TEXT, parse_mode="HTML", reply_markup=kb_main(message.from_user.id))


# ─────────────────────────────────────────────
#  ГЛАВНОЕ МЕНЮ
# ─────────────────────────────────────────────

@dp.callback_query(F.data == "main_menu")
async def cb_main_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text(WELCOME_TEXT, parse_mode="HTML", reply_markup=kb_main(call.from_user.id))
    await call.answer()


# ─────────────────────────────────────────────
#  СОЗДАТЬ СДЕЛКУ
# ─────────────────────────────────────────────

@dp.callback_query(F.data == "create_deal")
async def cb_create_deal(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text(
        "🛒 <b>Выберите объект сделки:</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🎁 Gift",         callback_data="obj_gift"),
                InlineKeyboardButton(text="📦 Другой товар", callback_data="obj_other"),
            ],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")],
        ])
    )
    await call.answer()


# ─────────────────────────────────────────────
#  GIFT
# ─────────────────────────────────────────────

@dp.callback_query(F.data == "obj_gift")
async def cb_obj_gift(call: CallbackQuery):
    await call.message.edit_text(
        f"🎁 <b>Gift-сделка</b>\n\n"
        f"Отправьте гаранту gift и напишите номер сделки.\n\n"
        f"👤 Гарант: {GUARANTOR_CONTACT}\n"
        f"📝 Укажите номер сделки в сообщении гаранту.",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📞 Контакты гаранта", url=f"https://t.me/{GUARANTOR_CONTACT.lstrip('@')}")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="create_deal")],
        ])
    )
    await call.answer()


# ─────────────────────────────────────────────
#  ДРУГОЙ ТОВАР — выбор валюты
# ─────────────────────────────────────────────

@dp.callback_query(F.data == "obj_other")
async def cb_obj_other(call: CallbackQuery):
    await call.message.edit_text(
        "💱 <b>Выберите валюту сделки:</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="⭐ Stars", callback_data="cur_STARS"),
                InlineKeyboardButton(text="₽ RUB",   callback_data="cur_RUB"),
            ],
            [
                InlineKeyboardButton(text="💵 USDT",  callback_data="cur_USDT"),
                InlineKeyboardButton(text="💎 TON",   callback_data="cur_TON"),
            ],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="create_deal")],
        ])
    )
    await call.answer()


# ─────────────────────────────────────────────
#  ВЫБОР ВАЛЮТЫ
# ─────────────────────────────────────────────

@dp.callback_query(F.data.startswith("cur_"))
async def cb_currency(call: CallbackQuery, state: FSMContext):
    currency = call.data.split("_")[1]
    await state.update_data(currency=currency)
    await state.set_state(Deal.amount)
    req = REQUISITES.get(currency, "—")
    ce = {"RUB": "₽", "USDT": "💵", "TON": "💎", "STARS": "⭐"}.get(currency, currency)
    await call.message.edit_text(
        f"{ce} <b>Валюта: {currency}</b>\n\n"
        f"📋 Реквизиты для оплаты:\n<code>{req}</code>\n\n"
        f"✏️ <b>Введите сумму сделки:</b>",
        parse_mode="HTML",
        reply_markup=kb_back("obj_other")
    )
    await call.answer()


# ─────────────────────────────────────────────
#  ВВОД СУММЫ
# ─────────────────────────────────────────────

@dp.message(Deal.amount)
async def handle_amount(message: Message, state: FSMContext):
    text = message.text.strip()
    try:
        amount = float(text.replace(",", "."))
        if amount <= 0:
            raise ValueError
    except ValueError:
        await message.answer(
            "❌ <b>Неверный формат!</b>\n\nВведите сумму числом, например: <code>100</code> или <code>25.50</code>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔄 Вернуться к вводу суммы", callback_data="retry_amount")]
            ])
        )
        return
    await state.update_data(amount=text)
    await state.set_state(Deal.item)
    await message.answer(
        "📦 <b>Введите название товара/услуги:</b>",
        parse_mode="HTML",
        reply_markup=kb_back("retry_amount")
    )


@dp.callback_query(F.data == "retry_amount")
async def cb_retry_amount(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    currency = data.get("currency", "?")
    await state.set_state(Deal.amount)
    req = REQUISITES.get(currency, "—")
    ce = {"RUB": "₽", "USDT": "💵", "TON": "💎", "STARS": "⭐"}.get(currency, currency)
    await call.message.edit_text(
        f"{ce} <b>Валюта: {currency}</b>\n\n"
        f"📋 Реквизиты:\n<code>{req}</code>\n\n"
        f"✏️ <b>Введите сумму сделки:</b>",
        parse_mode="HTML",
        reply_markup=kb_back("obj_other")
    )
    await call.answer()


# ─────────────────────────────────────────────
#  ВВОД ТОВАРА
# ─────────────────────────────────────────────

@dp.message(Deal.item)
async def handle_item(message: Message, state: FSMContext):
    await state.update_data(item=message.text.strip())
    await state.set_state(Deal.requisites)
    await message.answer(
        "💳 <b>Укажите ваши реквизиты для получения выплаты:</b>\n\n"
        "Например: номер карты, кошелёк, username и т.д.",
        parse_mode="HTML",
        reply_markup=kb_back("retry_item")
    )


@dp.callback_query(F.data == "retry_item")
async def cb_retry_item(call: CallbackQuery, state: FSMContext):
    await state.set_state(Deal.item)
    await call.message.edit_text(
        "📦 <b>Введите название товара/услуги:</b>",
        parse_mode="HTML",
        reply_markup=kb_back("retry_amount")
    )
    await call.answer()


@dp.message(Deal.requisites)
async def handle_requisites(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    currency = data.get("currency", "?")
    amount = data.get("amount", "?")
    item = data.get("item", "?")
    user_req = message.text.strip()
    deal_id = gen_deal_id()
    deals_db[deal_id] = {
        "item": item, "amount": amount, "currency": currency,
        "requisites": user_req, "status": "Ожидает подтверждения",
        "user_id": message.from_user.id,
    }
    deal_link = "https://t.me/" + BOT_USERNAME + "?start=deal_" + deal_id
    ce = {"RUB": "₽", "USDT": "💵", "TON": "💎", "STARS": "⭐"}.get(currency, currency)
    await message.answer(
        f"✅ <b>Сделка #{deal_id} создана!</b>\n\n"
        f"📦 Товар: {item}\n"
        f"💰 Сумма: {amount} {ce} {currency}\n"
        f"💳 Реквизиты: <code>{user_req}</code>\n\n"
        f"🔗 Ссылка на сделку:\n{deal_link}\n\n"
        f"⏳ Статус: 🟡 Ожидает подтверждения\n\n"
        f"📌 Отправьте ссылку второй стороне для подтверждения.",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📝 Создать ещё сделку", callback_data="create_deal")],
            [
                InlineKeyboardButton(text="📋 Мои сделки", callback_data="my_deals"),
                InlineKeyboardButton(text="🆘 Поддержка",  callback_data="support"),
            ],
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")],
        ])
    )


@dp.callback_query(F.data == "my_deals")
async def cb_my_deals(call: CallbackQuery):
    user_id = call.from_user.id
    user_deals = [(did, d) for did, d in deals_db.items() if d["user_id"] == user_id]
    total_success = fake_stats["success"]
    total_fail = fake_stats["fail"]
    total = len(user_deals) + total_success + total_fail
    lines = [
        "📋 <b>Мои сделки</b>\n",
        f"✅ Успешных: <b>{total_success}</b>",
        f"❌ Неуспешных: <b>{total_fail}</b>",
        f"📊 Всего: <b>{total}</b>\n",
    ]
    if user_deals:
        lines.append("🗂 <b>Последние сделки:</b>")
        for did, d in user_deals[-10:]:
            ce = {"RUB": "₽", "USDT": "💵", "TON": "💎", "STARS": "⭐"}.get(d["currency"], "")
            lines.append(f"🔖 <b>#{did}</b> — {d['item']}\n   💰 {d['amount']} {ce} {d['currency']} | {d['status']}")
    else:
        lines.append("Сделок пока нет. Создайте первую! 🚀")
    await call.message.edit_text("\n".join(lines), parse_mode="HTML", reply_markup=kb_back("main_menu"))
    await call.answer()


@dp.callback_query(F.data == "support")
async def cb_support(call: CallbackQuery):
    buttons = [
        [InlineKeyboardButton(text=c, url="https://t.me/" + c.lstrip("@"))]
        for c in SUPPORT_CONTACTS
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")])
    contacts_text = "\n".join(f"👤 {c}" for c in SUPPORT_CONTACTS)
    await call.message.edit_text(
        f"🆘 <b>Поддержка Jonny Howl</b>\n\n"
        f"Если у вас возникли вопросы — мы всегда на связи!\n\n"
        f"{contacts_text}\n\n"
        f"⏰ Время работы: 24/7\n\n"
        f"📌 Опишите проблему и мы поможем в кратчайшие сроки.",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await call.answer()


@dp.callback_query(F.data == "about")
async def cb_about(call: CallbackQuery):
    await call.message.edit_text(
        "ℹ️ <b>О нас — Jonny Howl</b>\n\n"
        "💎 Надёжный гарант-сервис для безопасного проведения сделок.\n\n"
        "🛡 Защищаем интересы обеих сторон.\n"
        "⚡ Быстро, удобно, безопасно.\n\n"
        "📄 Подробнее читайте в нашей статье:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📖 Читать статью", url=ABOUT_URL)],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")],
        ])
    )
    await call.answer()


@dp.message(Command("addsuccess"))
async def cmd_add_success(message: Message):
    args = message.text.split()
    try:
        n = int(args[1]) if len(args) > 1 else 1
        if n <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Использование: /addsuccess [число]")
        return
    fake_stats["success"] += n
    await message.answer(
        f"✅ Добавлено <b>{n}</b> успешных сделок.\nИтого успешных: <b>{fake_stats['success']}</b>",
        parse_mode="HTML"
    )


@dp.message(Command("addfail"))
async def cmd_add_fail(message: Message):
    args = message.text.split()
    try:
        n = int(args[1]) if len(args) > 1 else 1
        if n <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Использование: /addfail [число]")
        return
    fake_stats["fail"] += n
    await message.answer(
        f"❌ Добавлено <b>{n}</b> неуспешных сделок.\nИтого неуспешных: <b>{fake_stats['fail']}</b>",
        parse_mode="HTML"
    )


@dp.message(Command("resetstats"))
async def cmd_reset_stats(message: Message):
    fake_stats["success"] = 0
    fake_stats["fail"] = 0
    await message.answer("🔄 Накрученная статистика сброшена.")


@dp.message(Command("stats"))
async def cmd_stats(message: Message):
    await message.answer(
        f"📊 <b>Статистика (накрутка):</b>\n\n"
        f"✅ Успешных: <b>{fake_stats['success']}</b>\n"
        f"❌ Неуспешных: <b>{fake_stats['fail']}</b>",
        parse_mode="HTML"
    )


@dp.message()
async def handle_other(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Используйте меню:", reply_markup=kb_main())


async def main():
    import traceback
    try:
        await dp.start_polling(bot)
    except Exception:
        traceback.print_exc()
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
