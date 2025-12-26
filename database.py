import aiosqlite
import random
import string

DB_NAME = "bot.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS wishlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                item TEXT,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS groups (
                group_id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE,
                name TEXT,
                creator_id INTEGER,
                FOREIGN KEY(creator_id) REFERENCES users(user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS group_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER,
                user_id INTEGER,
                FOREIGN KEY(group_id) REFERENCES groups(group_id),
                FOREIGN KEY(user_id) REFERENCES users(user_id),
                UNIQUE(group_id, user_id)
            )
        """)
        await db.commit()

async def add_user(user_id, username, full_name):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username, full_name) VALUES (?, ?, ?)",
            (user_id, username, full_name)
        )
        await db.commit()

async def add_wishlist_item(user_id, item):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO wishlists (user_id, item) VALUES (?, ?)",
            (user_id, item)
        )
        await db.commit()

async def get_wishlist(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT id, item FROM wishlists WHERE user_id = ?", (user_id,)) as cursor:
            return await cursor.fetchall()

async def remove_wishlist_item(item_id, user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "DELETE FROM wishlists WHERE id = ? AND user_id = ?",
            (item_id, user_id)
        )
        await db.commit()

async def create_group(user_id, name):
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "INSERT INTO groups (code, name, creator_id) VALUES (?, ?, ?)",
            (code, name, user_id)
        )
        group_id = cursor.lastrowid
        await db.execute(
            "INSERT INTO group_members (group_id, user_id) VALUES (?, ?)",
            (group_id, user_id)
        )
        await db.commit()
    return code

async def join_group(user_id, code):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT group_id, name FROM groups WHERE code = ?", (code,)) as cursor:
            group = await cursor.fetchone()
            if not group:
                return None, None # Group not found
            
            group_id, name = group
            try:
                await db.execute(
                    "INSERT INTO group_members (group_id, user_id) VALUES (?, ?)",
                    (group_id, user_id)
                )
                await db.commit()
                return group_id, name
            except aiosqlite.IntegrityError:
                return group_id, name # Already in group

async def leave_group(user_id, code):
    async with aiosqlite.connect(DB_NAME) as db:
        # Find group_id first to verify code and existence
        async with db.execute("SELECT group_id FROM groups WHERE code = ?", (code,)) as cursor:
            group = await cursor.fetchone()
            if not group:
                return False
            group_id = group[0]
        
        await db.execute(
            "DELETE FROM group_members WHERE group_id = ? AND user_id = ?",
            (group_id, user_id)
        )
        await db.commit()
        return True

async def get_user_groups(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT g.code, g.name 
            FROM groups g 
            JOIN group_members gm ON g.group_id = gm.group_id 
            WHERE gm.user_id = ?
        """, (user_id,)) as cursor:
            return await cursor.fetchall()

async def get_group_members(code):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT u.full_name, u.username 
            FROM users u 
            JOIN group_members gm ON u.user_id = gm.user_id 
            JOIN groups g ON gm.group_id = g.group_id 
            WHERE g.code = ?
        """, (code,)) as cursor:
            return await cursor.fetchall()
