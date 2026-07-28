from app.database.init_db import init_database


def main() -> None:
    init_database()
    print("NEXDRIVE 数据库初始化完成。")


if __name__ == "__main__":
    main()
