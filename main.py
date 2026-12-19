import os
import asyncio
import smtplib
from email.message import EmailMessage
from maxapi import Bot, Dispatcher
from maxapi.filters.command import CommandStart
from maxapi.types import BotStarted, MessageCreated

TOKEN = os.getenv("BOT_TOKEN")
MAIL_USER = os.getenv("MAIL_USER")
MAIL_PASS = os.getenv("MAIL_PASS")
MAIL_TO = os.getenv("MAIL_TO", MAIL_USER)
JURIST_CHAT_ID = -82616258804436

print("ENV:", bool(TOKEN), bool(MAIL_USER), bool(MAIL_PASS), bool(MAIL_TO), JURIST_CHAT_ID)

bot = Bot(token=TOKEN)
dp = Dispatcher()

STEPS = [
    (1, "Паспорт", False, True, "Сфотографируйте ВСЕ заполненные страницы паспорта. Когда все фото отправите — напишите «да». Если нет документа — «нет». Если не получается — «не могу получить»."),
    (2, "ИНН", False, False, "Госуслуги → Документы → ИНН. Напишите «да» после отправки, «нет» если нет, «не могу получить» если не получается."),
    (3, "СНИЛС", False, False, "Госуслуги → Документы → СНИЛС. «да» после отправки, «нет» если нет, «не могу получить» если не получается."),
    (4, "Трудовая книжка", False, True, "Госуслуги → Справки → Трудовая книжка. «да» после отправки, «нет» если нет, «не могу получить» если не получается."),
    (5, "Свидетельство о браке / расторжении", True, False, "Если есть. Госуслуги / ЗАГС. «да» / «нет» / «не могу получить»."),
    (6, "Свидетельства о рождении детей", True, True, "Если есть. «да» / «нет» / «не могу получить»."),
    (7, "Брачный договор", True, True, "Если есть. «да» / «нет» / «не могу получить»."),
    (8, "Справка о судимости", False, False, "Госуслуги → Справка об отсутствии судимости. «да» / «нет» / «не могу получить»."),
    (9, "Доходы за 3 года (2-НДФЛ)", False, True, "Госуслуги → Доходы и налоги → 2-НДФЛ. За каждый год отдельно. «да» / «нет» / «не могу получить»."),
    (10, "ИЛС (стаж и начисления)", False, True, "Госуслуги → Пенсии и пособия → Извещение о состоянии лицевого счёта. «да» / «нет» / «не могу получить»."),
    (11, "Банки: договоры, остаток, задолженность", False, True, "Личный кабинет банка. По каждому банку/договору отдельно. «да» / «нет» / «не могу получить»."),
    (12, "Счёт цифрового рубля", True, False, "Ваш банк; если не открывался — интернет-приёмная Банка России. «да» / «нет» / «не могу получить»."),
    (13, "Банковские счета и выписки", False, True, "nalog.gov.ru → Профиль → Сведения → Счета. PDF (нужна ЭП из ЛК). «да» / «нет» / «не могу получить»."),
    (14, "Задолженность по налогам", False, True, "nalog.gov.ru → Единый налоговый счёт → запрос справки → PDF. «да» / «нет» / «не могу получить»."),
    (15, "Отчёты БКИ", False, True, "nbki.ru → ЛК → Госуслуги → заказать отчёт → PDF. «да» / «нет» / «не могу получить»."),
    (16, "Транспорт", False, True, "Госуслуги → Авто. Права. Транспорт → Сокращённая выписка. «да» / «нет» / «не могу получить»."),
    (17, "Недвижимость (ЕГРН)", False, True, "Госуслуги → Справки и выписки → Недвижимость → Онлайн-выписка. «да» / «нет» / «не могу получить»."),
    (18, "Справка об отсутствии ИП", False, False, "egrul.nalog.ru → ИНН → PDF (не ранее 5 рабочих дней до подачи). «да» / «нет» / «не могу получить»."),
    (19, "Список долгов", False, False, "Напишите одним сообщением обо всех долгах: банки и МФО — кому и сколько; ЖКХ — УК/ТСЖ, сумма, период; налоги, штрафы, расписки, алименты, поручительства, другие долги; когда образовались; почему (болезнь, потеря работы, снижение дохода и др.). Прикрепите документ, если есть."),
]

user_state = {}

def list_text():
    lines = [
        "Документы на банкротство.\n",
        "На каждом шаге: пришлите файл(ы), затем напишите «да». Если документа нет — «нет». Если не получается — «не могу получить».\n",
    ]
    for n, name, opt, multi, _ in STEPS:
        lines.append(f"{n}. {name}" + (" (если есть)" if opt else "") + (" — может быть несколько файлов" if multi else ""))
    return "\n".join(lines)

def get_uid(event):
    msg = getattr(event, "message", None)
    if msg and getattr(msg, "recipient", None):
        return msg.recipient.chat_id
    return getattr(event, "chat_id", None)

def send_mail(subject, body):
    try:
        msg = EmailMessage()
        msg["From"] = MAIL_USER
        msg["To"] = MAIL_TO
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP_SSL("smtp.mail.ru", 465) as s:
            s.login(MAIL_USER, MAIL_PASS)
            s.send_message(msg)
        print("MAIL OK:", subject)
    except Exception as e:
        print("MAIL ERROR:", repr(e))

async def send_step(uid, idx):
    n, name, opt, multi, hint = STEPS[idx]
    await bot.send_message(chat_id=uid, text=f"{n}/19. {name}\n\n{hint}")

async def start_flow(uid):
    user_state[uid] = {"idx": 0, "status": {}, "docs": []}
    await bot.send_message(chat_id=uid, text=list_text())
    await send_step(uid, 0)

async def send_to_jurist(title, urls, is_text=False):
    try:
        if is_text:
            await bot.send_message(chat_id=JURIST_CHAT_ID, text=f"{title}:\n\n{urls}")
        else:
            text = f"Документ: {title}\n" + "\n".join(urls)
            await bot.send_message(chat_id=JURIST_CHAT_ID, text=text)
        print("CHAT OK:", title)
    except Exception as e:
        print("CHAT ERROR:", repr(e))
        try:
            await bot.send_message(chat_id=JURIST_CHAT_ID, text=f"ОШИБКА ОТПРАВКИ: {repr(e)}")
        except Exception:
            pass

async def finish(uid):
    st = user_state.pop(uid, None)
    if not st:
        return
    summary = "Сводка по сбору:\n" + "\n".join(f"{k}: {v}" for k, v in st["status"].items())
    send_mail("Банкротство: сбор завершён", summary)
    await send_to_jurist("Сводка по сбору", summary, is_text=True)
    await bot.send_message(chat_id=uid, text="Все документы собраны. Сообщите юристу, что всё сделали.")

async def next_step(uid):
    st = user_state[uid]
    nxt = st["idx"] + 1
    if nxt >= len(STEPS):
        await finish(uid)
        return
    st["idx"] = nxt
    await send_step(uid, nxt)

@dp.bot_started()
async def on_bot_started(event: BotStarted):
    await start_flow(event.chat_id)

@dp.message_created(CommandStart())
async def on_cmd_start(event: MessageCreated):
    uid = get_uid(event)
    await start_flow(uid)

@dp.message_created()
async def on_message(event: MessageCreated):
    uid = get_uid(event)
    body = getattr(event.message, "body", None)
    text = (getattr(body, "text", None) or "").strip().lower()
    attachments = getattr(body, "attachments", None) or []

    if text == "/id":
        await bot.send_message(chat_id=uid, text=f"chat_id: {uid}")
        return

    if uid not in user_state:
        await start_flow(uid)
        return

    st = user_state[uid]
    idx = st["idx"]
    n, name, opt, multi, hint = STEPS[idx]

    # Шаг 19 — текст
    if idx == 18:
        if text and not attachments:
            st["status"][name] = "получено"
            send_mail("Банкротство: список долгов", f"Клиент: {uid}\n\n{text}")
            await send_to_jurist(f"Список долгов (клиент {uid})", text, is_text=True)
            await finish(uid)
        elif attachments:
            await bot.send_message(chat_id=uid, text="Нужен текст, не файл.")
        else:
            await bot.send_message(chat_id=uid, text="Напишите список долгов одним сообщением.")
        return

    if text in ("да", "все", "всё", "готово", "загрузил", "загрузила"):
        st["status"][name] = "получено"
        if st["docs"]:
            urls = list(st["docs"])
            await send_to_jurist(name, urls)
            send_mail(f"Банкротство: {name}", f"Клиент: {uid}\n" + "\n".join(urls))
            st["docs"] = []
        await bot.send_message(chat_id=uid, text="Принято!")
        await next_step(uid)
        return

    if text in ("нет", "нету", "отсутствует"):
        if opt:
            st["status"][name] = "нет"
            await bot.send_message(chat_id=uid, text="Ок.")
            await next_step(uid)
        else:
            await bot.send_message(chat_id=uid, text="Этот документ обязателен. Если не получается — напишите «не могу получить».")
        return

    if "не могу" in text or "не получается" in text:
        st["status"][name] = "не может получить"
        send_mail("Банкротство: не может получить", f"Клиент: {uid}\nДокумент: {name}")
        await send_to_jurist(f"Не может получить: {name}", f"Клиент {uid}", is_text=True)
        await bot.send_message(chat_id=uid, text="Понял, отметил. Жду остальные документы или напишите «да», когда загрузите всё.")
        return

    if "где" in text or "получить" in text:
        await bot.send_message(chat_id=uid, text=hint)
        return

    if attachments:
        urls = []
        for att in attachments:
            url = getattr(att, "url", None) or getattr(att, "payload", {}).get("url")
            if url:
                urls.append(url)
        if urls:
            st["docs"].extend(urls)
        if multi:
            pass
        else:
            st["status"][name] = "получено"
            await send_to_jurist(name, urls or ["файл без ссылки"])
            send_mail(f"Банкротство: {name}", f"Клиент: {uid}\n" + "\n".join(urls or ["файл"]))
            await bot.send_message(chat_id=uid, text="Принято!")
            await next_step(uid)
        return

    await bot.send_message(chat_id=uid, text=f"Жду документ: {name}. Подсказка: {hint}")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
