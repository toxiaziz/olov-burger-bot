from datetime import datetime, timedelta, timezone

import database as db


TZ = timezone(timedelta(hours=5))


async def ensure_profile(uid):
    await db.execute(
        "INSERT OR IGNORE INTO game_profiles(user_id) VALUES(?)", uid)


async def profile(uid):
    await ensure_profile(uid)
    row = await db.fetchone(
        "SELECT * FROM game_profiles WHERE user_id=?", uid)
    level = max(1, int((row["xp"] or 0) // 500) + 1)
    if level != row["level"]:
        await db.execute(
            "UPDATE game_profiles SET level=? WHERE user_id=?", level, uid)
    return await db.fetchone(
        "SELECT * FROM game_profiles WHERE user_id=?", uid)


async def leaderboard(limit=10):
    return await db.fetch(
        """SELECT gp.user_id, gp.coins, gp.xp, gp.level,
                  COALESCE(u.name, 'Foydalanuvchi') name
           FROM game_profiles gp LEFT JOIN users u ON u.id=gp.user_id
           ORDER BY gp.coins DESC, gp.xp DESC LIMIT ?""", limit)


async def click(uid, amount):
    amount = max(1, min(int(amount), 10))
    await ensure_profile(uid)
    xp = amount
    await db.execute(
        "UPDATE game_profiles SET coins=coins+?, xp=xp+? WHERE user_id=?",
        amount, xp, uid)
    await db.execute(
        "INSERT INTO game_events(user_id,kind,delta,created) VALUES(?,?,?,?)",
        uid, "click", amount, datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"))
    return await profile(uid)


async def daily(uid):
    await ensure_profile(uid)
    row = await profile(uid)
    today = datetime.now(TZ).date()
    last = datetime.strptime(row["last_daily"], "%Y-%m-%d").date() if row["last_daily"] else None
    if last == today:
        return {"ok": False, "reason": "Bugun sovg‘a olingan"}
    streak = (row["daily_streak"] + 1) if last == today - timedelta(days=1) else 1
    reward = 20 + min(streak - 1, 6) * 10
    await db.execute(
        """UPDATE game_profiles
           SET coins=coins+?, xp=xp+?, daily_streak=?, last_daily=?
           WHERE user_id=?""",
        reward, reward, streak, today.strftime("%Y-%m-%d"), uid)
    await db.execute(
        "INSERT INTO game_events(user_id,kind,delta,created) VALUES(?,?,?,?)",
        uid, "daily", reward, datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"))
    return {"ok": True, "reward": reward, "streak": streak}


async def mini_game(uid, score):
    score = max(0, min(int(score), 100))
    await ensure_profile(uid)
    reward = score // 5
    await db.execute(
        "UPDATE game_profiles SET coins=coins+?, xp=xp+? WHERE user_id=?",
        reward, score, uid)
    await db.execute(
        "INSERT INTO game_events(user_id,kind,delta,created) VALUES(?,?,?,?)",
        uid, "mini_game", reward, datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"))
    return {"reward": reward, "profile": await profile(uid)}


async def convert(uid, coins):
    coins = max(100, int(coins))
    if coins % 100:
        return {"ok": False, "reason": "Almashtirish 100 tangadan oshadi"}
    row = await profile(uid)
    if row["coins"] < coins:
        return {"ok": False, "reason": "Tangalar yetarli emas"}
    som = coins * 10
    await db.execute(
        "UPDATE game_profiles SET coins=coins-? WHERE user_id=?", coins, uid)
    await db.execute(
        "UPDATE users SET bonus=bonus+? WHERE id=?", som, uid)
    await db.execute(
        "INSERT INTO game_events(user_id,kind,delta,created) VALUES(?,?,?,?)",
        uid, "convert", -coins, datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"))
    return {"ok": True, "bonus": som}


async def add_referral(referrer, uid):
    if referrer == uid:
        return
    await ensure_profile(referrer)
    await ensure_profile(uid)
    row = await db.fetchone(
        "SELECT referrer FROM game_profiles WHERE user_id=?", uid)
    if row and row["referrer"] is None:
        await db.execute(
            "UPDATE game_profiles SET referrer=? WHERE user_id=?", referrer, uid)
        await db.execute(
            "UPDATE game_profiles SET coins=coins+500, referrals=referrals+1, xp=xp+100 "
            "WHERE user_id=?", referrer)
