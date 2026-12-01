import asyncio
import logging
import json
import hashlib
import hmac
from pathlib import Path
from urllib.parse import parse_qsl

from aiogram import BaseMiddleware, Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import ErrorEvent, MenuButtonWebApp, WebAppInfo
from aiohttp import web

import config
import database
from handlers import admin, cart, game, menu, order, profile, search, start
from keyboards.main_menu import ALL_BUTTONS
from services import game_service, order_service, product_service

BASE_DIR = Path(__file__).resolve().parent


def row_dict(row):
    return dict(row) if row is not None else None


def summary_dict(summary):
    data = dict(summary)
    data["items"] = [row_dict(item) for item in summary["items"]]
    return data


class ResetState(BaseMiddleware):
    """Menyu tugmasi yoki buyruq bosilsa, boshlangan jarayon bekor bo'ladi."""

    async def __call__(self, handler, event, data):
        text = event.text or ""
        if text in ALL_BUTTONS or text.startswith("/"):
            await data["state"].clear()
            data["raw_state"] = None
        return await handler(event, data)


def valid_telegram_init_data(init_data: str) -> dict | None:
    if not config.BOT_TOKEN or not init_data:
        return None
    values = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = values.pop("hash", None)
    if not received_hash:
        return None
    check_string = "\n".join(
        f"{key}={values[key]}" for key in sorted(values)
    )
    secret = hmac.new(
        b"WebAppData", config.BOT_TOKEN.encode(), hashlib.sha256
    ).digest()
    expected = hmac.new(
        secret, check_string.encode(), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        return None
    try:
        user = json.loads(values["user"])
        return user
    except (json.JSONDecodeError, KeyError):
        return None


async def mini_app_index(request):
    path = BASE_DIR / "webapp" / "index.html"
    return web.FileResponse(path)


async def health(request):
    return web.json_response({"ok": True, "service": "olov-burger"})


async def mini_app_image(request):
    name = request.match_info["name"]
    path = (BASE_DIR / "images" / name).resolve()
    if path.parent != (BASE_DIR / "images").resolve() and BASE_DIR.resolve() not in path.parents:
        return web.Response(status=404)
    if not path.is_file():
        return web.Response(status=404)
    return web.FileResponse(path)


async def mini_app_api(request):
    try:
        body = await request.json()
    except json.JSONDecodeError:
        return web.json_response({"ok": False, "reason": "Noto‘g‘ri JSON so‘rov"}, status=400)
    init_data = body.get("initData", "")
    user = valid_telegram_init_data(init_data)
    if not user:
        return web.json_response({"ok": False, "reason": "Telegram tasdiqlanmagan"}, status=401)
    uid = int(user["id"])
    action = body.get("action")

    if action == "profile":
        profile = await game_service.profile(uid)
        rows = await game_service.leaderboard()
        return web.json_response({"ok": True, "profile": dict(profile),
                                  "leaderboard": [dict(row) for row in rows]})
    if action == "catalog":
        categories = await product_service.categories()
        cid = int(body.get("category", 0))
        products = await product_service.by_category(cid) if cid else []
        return web.json_response({
            "ok": True,
            "categories": [dict(row) for row in categories],
            "products": [dict(row) for row in products],
        })
    if action == "cart":
        summary = await order_service.summary(uid)
        return web.json_response({"ok": True, "cart": summary_dict(summary)})
    if action == "cart_add":
        pid = int(body.get("product", 0))
        qty = int(body.get("qty", 1))
        total = await order_service.change_qty(uid, pid, qty)
        summary = await order_service.summary(uid)
        return web.json_response({"ok": True, "qty": total, "cart": summary_dict(summary)})
    if action == "cart_set":
        pid = int(body.get("product", 0))
        qty = int(body.get("qty", 0))
        summary = await order_service.summary(uid)
        current = next((int(item["qty"]) for item in summary["items"] if int(item["id"]) == pid), 0)
        total = await order_service.change_qty(uid, pid, qty - current)
        summary = await order_service.summary(uid)
        return web.json_response({"ok": True, "qty": total, "cart": summary_dict(summary)})
    if action == "cart_clear":
        await order_service.clear_cart(uid)
        summary = await order_service.summary(uid)
        return web.json_response({"ok": True, "cart": summary_dict(summary)})
    if action == "history":
        rows = await order_service.history(uid)
        return web.json_response({"ok": True, "orders": [dict(row) for row in rows]})
    if action == "checkout":
        name = str(body.get("name", "")).strip()
        phone = str(body.get("phone", "")).strip()
        address = str(body.get("address", "")).strip()
        if not name or not phone or not address:
            return web.json_response({"ok": False, "reason": "Ism, telefon va manzilni kiriting"}, status=400)
        oid = await order_service.create_order(uid, {
            "name": name, "phone": phone, "address": address,
            "comment": str(body.get("comment", "")).strip(),
        })
        if not oid:
            return web.json_response({"ok": False, "reason": "Savatcha bo‘sh"}, status=400)
        return web.json_response({"ok": True, "orderId": oid})
    if action == "app_data":
        categories = await product_service.categories()
        cid = int(body.get("category", 0)) or (categories[0]["id"] if categories else 0)
        products = await product_service.by_category(cid) if cid else []
        summary = await order_service.summary(uid)
        profile = await game_service.profile(uid)
        rows = await game_service.leaderboard()
        return web.json_response({
            "ok": True,
            "appName": config.APP_NAME,
            "categories": [dict(row) for row in categories],
            "products": [dict(row) for row in products],
            "cart": summary_dict(summary),
            "profile": dict(profile),
            "leaderboard": [dict(row) for row in rows],
        })
    if action == "click":
        amount = int(body.get("amount", 1))
        profile = await game_service.click(uid, amount)
        return web.json_response({"ok": True, "profile": dict(profile)})
    if action == "daily":
        return web.json_response(await game_service.daily(uid))
    if action == "mini_game":
        result = await game_service.mini_game(uid, int(body.get("score", 0)))
        result["profile"] = dict(result["profile"])
        return web.json_response({"ok": True, **result})
    if action == "convert":
        return web.json_response(await game_service.convert(uid, int(body.get("coins", 100))))
    return web.json_response({"ok": False, "reason": "Noma'lum harakat"}, status=400)


async def start_web_app():
    app = web.Application()
    app.router.add_get("/", mini_app_index)
    app.router.add_get("/health", health)
    app.router.add_post("/api", mini_app_api)
    app.router.add_get("/images/{name:.*}", mini_app_image)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", config.WEB_APP_PORT)
    await site.start()
    logging.info("Mini App server: http://0.0.0.0:%s", config.WEB_APP_PORT)
    return runner


async def on_error(event: ErrorEvent):
    logging.error("Xatolik", exc_info=event.exception)
    update = event.update
    try:
        if update.callback_query:
            await update.callback_query.answer("Xatolik yuz berdi, qayta urinib ko‘ring.")
        elif update.message:
            await update.message.answer("Xatolik yuz berdi, qayta urinib ko‘ring.")
    except Exception:
        logging.exception("Xato haqida xabar yuborilmadi")


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.info(
        "BOT_TOKEN status: %s",
        "configured" if config.BOT_TOKEN else "missing",
    )
    if not config.BOT_TOKEN:
        raise SystemExit(".env fayliga BOT_TOKEN yozing")
    if not config.ADMIN_IDS:
        logging.warning("ADMIN_ID yozilmagan: admin panel ishlamaydi")
    await database.init_db()
    bot = Bot(config.BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    if config.WEB_APP_URL:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text=f"🍔 {config.APP_NAME}",
                web_app=WebAppInfo(url=config.WEB_APP_URL.rstrip("/") + "/"),
            )
        )
    dp = Dispatcher()  # buyurtma jarayoni xotirada, qolgan ma'lumotlar bazada
    dp.message.outer_middleware(ResetState())
    dp.errors.register(on_error)
    dp.include_routers(start.router, game.router, admin.router, menu.router, search.router,
                       cart.router, order.router, profile.router)
    await bot.delete_webhook()  # avvalgi Cloudflare ulanishi bo'lsa, uziladi
    web_runner = await start_web_app()
    try:
        await dp.start_polling(bot)
    finally:
        await web_runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
