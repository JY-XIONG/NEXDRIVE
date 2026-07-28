"""Create explicitly labelled, idempotent development demonstration data."""

import argparse
from datetime import date
from decimal import Decimal

from app.database.init_db import init_database
from app.database.session import SessionLocal
from app.models import Vehicle
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest
from app.schemas.driving_record import DrivingRecordCreate
from app.schemas.maintenance import MaintenanceCreate
from app.schemas.vehicle import VehicleCreate
from app.services.auth_service import AuthService
from app.services.driving_service import DrivingService
from app.services.maintenance_service import MaintenanceService
from app.services.vehicle_service import VehicleService

DEMO_USERNAME = "nexdrive_demo"
DEMO_EMAIL = "nexdrive-demo@example.com"
DEMO_PASSWORD = "NexdriveDemo2026!"
FULL_DEMO_MARKER = "【全功能演示】"


def _month_start(offset: int) -> date:
    today = date.today()
    absolute = today.year * 12 + today.month - 1 + offset
    year, month_zero = divmod(absolute, 12)
    return date(year, month_zero + 1, 1)


def _record_date(offset: int, day: int) -> date:
    month = _month_start(offset)
    if offset == 0:
        day = min(day, date.today().day)
    return month.replace(day=day)


def seed() -> dict[str, int]:
    init_database()
    with SessionLocal() as db:
        users = UserRepository(db)
        user = users.by_username(DEMO_USERNAME)
        created_users = 0
        if user is None:
            user = AuthService(db).register(
                RegisterRequest(
                    username=DEMO_USERNAME,
                    email=DEMO_EMAIL,
                    password=DEMO_PASSWORD,
                )
            )
            created_users = 1
        vehicles = VehicleService(db)
        vehicle = next(
            (
                item
                for item in vehicles.list(user.id)
                if item.brand == "NEXDRIVE 演示"
                and item.model == "城市通勤车"
            ),
            None,
        )
        created_vehicles = 0
        if vehicle is None:
            vehicle = vehicles.create(
                user.id,
                VehicleCreate(
                    brand="NEXDRIVE 演示",
                    model="城市通勤车",
                    model_year=max(date.today().year - 2, 1886),
                    fuel_type="汽油",
                    current_mileage=Decimal("38620"),
                    purchase_date=None,
                    license_plate=None,
                    vin=None,
                ),
            )
            created_vehicles = 1

        driving = DrivingService(db)
        existing_driving = {
            (item.record_date, item.remark)
            for item in driving.list(user.id, vehicle.id)
        }
        created_driving = 0
        for index, offset in enumerate(range(-5, 1), start=1):
            record_date = _month_start(offset).replace(day=min(8 + index, 20))
            remark = f"开发演示数据：第 {index} 个月通勤汇总"
            if (record_date, remark) in existing_driving:
                continue
            driving.create(
                user.id,
                DrivingRecordCreate(
                    vehicle_id=vehicle.id,
                    record_date=record_date,
                    distance=Decimal(str(420 + index * 35)),
                    fuel_consumption=Decimal("7.8") - Decimal(index) / 10,
                    fuel_cost=Decimal(str(260 + index * 18)),
                    charging_cost=Decimal("0"),
                    parking_cost=Decimal(str(45 + index * 3)),
                    toll_cost=Decimal(str(30 + index * 4)),
                    remark=remark,
                ),
            )
            created_driving += 1

        maintenance = MaintenanceService(db)
        existing_maintenance = {
            (item.maintenance_date, item.item)
            for item in maintenance.list(user.id, vehicle.id)
        }
        created_maintenance = 0
        samples = [
            (
                _month_start(-4).replace(day=12),
                Decimal("34800"),
                "更换机油与机油滤芯",
                Decimal("520"),
            ),
            (
                _month_start(-1).replace(day=18),
                Decimal("37950"),
                "轮胎与制动系统检查",
                Decimal("180"),
            ),
        ]
        for maintenance_date, mileage, item, cost in samples:
            if (maintenance_date, item) in existing_maintenance:
                continue
            maintenance.create(
                user.id,
                MaintenanceCreate(
                    vehicle_id=vehicle.id,
                    maintenance_date=maintenance_date,
                    mileage=mileage,
                    item=item,
                    cost=cost,
                    service_provider="开发演示服务站",
                    remark="仅用于本地开发与答辩演示",
                ),
            )
            created_maintenance += 1

        return {
            "created_users": created_users,
            "created_vehicles": created_vehicles,
            "created_driving_records": created_driving,
            "created_maintenance_records": created_maintenance,
        }


def _ensure_full_demo_vehicles(
    user_id: int, vehicles: VehicleService
) -> tuple[list[Vehicle], int]:
    owned = vehicles.list(user_id)
    created = 0
    primary = next(
        (item for item in owned if item.brand != "NEXDRIVE 演示"),
        None,
    )
    if primary is None:
        primary = vehicles.create(
            user_id,
            VehicleCreate(
                brand="NEXDRIVE 演示",
                model="城市燃油车",
                model_year=max(date.today().year - 3, 1886),
                fuel_type="汽油",
                current_mileage=Decimal("38620"),
                purchase_date=date(max(date.today().year - 3, 1886), 5, 18),
                license_plate="赣A·NEX00",
                vin="LNEXDRIVEDEMO0000",
            ),
        )
        created += 1

    specifications = [
        {
            "model": "纯电出行车",
            "model_year": max(date.today().year - 1, 1886),
            "fuel_type": "纯电",
            "current_mileage": Decimal("18680"),
            "purchase_date": date(max(date.today().year - 1, 1886), 8, 16),
            "license_plate": "赣A·NEX01",
            "vin": "LNEXDRIVEDEMO0001",
        },
        {
            "model": "混合动力长途车",
            "model_year": max(date.today().year - 2, 1886),
            "fuel_type": "插电式混合动力",
            "current_mileage": Decimal("29450"),
            "purchase_date": date(max(date.today().year - 2, 1886), 3, 10),
            "license_plate": "赣A·NEX02",
            "vin": "LNEXDRIVEDEMO0002",
        },
    ]
    demo_vehicles = []
    for specification in specifications:
        vehicle = next(
            (
                item
                for item in vehicles.list(user_id)
                if item.brand == "NEXDRIVE 演示"
                and item.model == specification["model"]
            ),
            None,
        )
        if vehicle is None:
            vehicle = vehicles.create(
                user_id,
                VehicleCreate(brand="NEXDRIVE 演示", **specification),
            )
            created += 1
        demo_vehicles.append(vehicle)
    return [primary, *demo_vehicles], created


def _seed_full_driving(
    user_id: int,
    vehicle: Vehicle,
    driving: DrivingService,
    scenario: str,
) -> int:
    existing = {
        (item.record_date, item.remark)
        for item in driving.list(user_id, vehicle.id)
    }
    created = 0
    trip_names = ["城市通勤", "周末出行", "跨城高速"]
    for month_index, offset in enumerate(range(-5, 1), start=1):
        for trip_index, day in enumerate((5, 14, 23), start=1):
            record_date = _record_date(offset, day)
            remark = (
                f"{FULL_DEMO_MARKER}{scenario}｜"
                f"{record_date:%Y-%m}｜{trip_names[trip_index - 1]}"
            )
            if (record_date, remark) in existing:
                continue
            distance = Decimal(90 + month_index * 18 + trip_index * 52)
            parking = Decimal(12 + month_index + trip_index * 4)
            toll = Decimal(0 if trip_index < 3 else 48 + month_index * 3)
            if scenario == "纯电":
                fuel_consumption = None
                fuel_cost = Decimal("0")
                charging_cost = (distance * Decimal("0.16")).quantize(
                    Decimal("0.01")
                )
            elif scenario == "混动":
                fuel_consumption = Decimal("5.60") - Decimal(month_index) / 10
                fuel_cost = (distance * Decimal("0.38")).quantize(Decimal("0.01"))
                charging_cost = (distance * Decimal("0.06")).quantize(
                    Decimal("0.01")
                )
            else:
                fuel_consumption = (
                    Decimal("7.90")
                    - Decimal(month_index) / 10
                    + Decimal(trip_index) / 20
                )
                fuel_cost = (distance * Decimal("0.58")).quantize(Decimal("0.01"))
                charging_cost = Decimal("0")
            driving.create(
                user_id,
                DrivingRecordCreate(
                    vehicle_id=vehicle.id,
                    record_date=record_date,
                    distance=distance,
                    fuel_consumption=fuel_consumption,
                    fuel_cost=fuel_cost,
                    charging_cost=charging_cost,
                    parking_cost=parking,
                    toll_cost=toll,
                    remark=remark,
                ),
            )
            created += 1
    return created


def _seed_full_maintenance(
    user_id: int,
    vehicle: Vehicle,
    maintenance: MaintenanceService,
    scenario: str,
) -> int:
    existing = {
        (item.maintenance_date, item.item)
        for item in maintenance.list(user_id, vehicle.id)
    }
    base_mileage = Decimal(str(vehicle.current_mileage))
    common = [
        (-5, 9, Decimal("520"), "更换空调滤芯并清洁风道"),
        (-3, 12, Decimal("260"), "轮胎换位、胎压与四轮定位检查"),
        (-1, 18, Decimal("380"), "制动系统与制动液检查"),
        (0, 8, Decimal("168"), "出行前全车安全检查"),
    ]
    specialized = {
        "纯电": [
            (-4, 16, Decimal("199"), "动力电池健康度与高压系统检测"),
            (-2, 20, Decimal("120"), "充电接口与底盘检查"),
        ],
        "混动": [
            (-4, 16, Decimal("680"), "更换机油机滤并检查混动系统"),
            (-2, 20, Decimal("220"), "动力电池冷却系统检查"),
        ],
        "燃油": [
            (-4, 16, Decimal("560"), "更换机油、机滤与空气滤芯"),
            (-2, 20, Decimal("320"), "火花塞、蓄电池与冷却液检查"),
        ],
    }
    created = 0
    for index, (offset, day, cost, item) in enumerate(
        [*common, *specialized[scenario]],
        start=1,
    ):
        maintenance_date = _record_date(offset, day)
        if (maintenance_date, item) in existing:
            continue
        maintenance.create(
            user_id,
            MaintenanceCreate(
                vehicle_id=vehicle.id,
                maintenance_date=maintenance_date,
                mileage=max(base_mileage - Decimal((7 - index) * 720), Decimal("0")),
                item=item,
                cost=cost,
                service_provider="NEXDRIVE 全功能演示服务中心",
                remark=(
                    f"{FULL_DEMO_MARKER}{scenario}车辆养护案例；"
                    "可用于记录查询、编辑、筛选、月报和智能助手演示"
                ),
            ),
        )
        created += 1
    return created


def seed_full_demo_for_user(username: str) -> dict[str, int]:
    """Add a comprehensive, repeatable dataset to an existing account."""
    init_database()
    with SessionLocal() as db:
        user = UserRepository(db).by_username(username)
        if user is None:
            raise ValueError(f"用户不存在：{username}")
        vehicle_service = VehicleService(db)
        vehicles, created_vehicles = _ensure_full_demo_vehicles(
            user.id, vehicle_service
        )
        driving = DrivingService(db)
        maintenance = MaintenanceService(db)
        created_driving = 0
        created_maintenance = 0
        for vehicle, scenario in zip(
            vehicles,
            ("燃油", "纯电", "混动"),
            strict=True,
        ):
            created_driving += _seed_full_driving(
                user.id, vehicle, driving, scenario
            )
            created_maintenance += _seed_full_maintenance(
                user.id, vehicle, maintenance, scenario
            )
        return {
            "created_users": 0,
            "created_vehicles": created_vehicles,
            "created_driving_records": created_driving,
            "created_maintenance_records": created_maintenance,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="准备 NEXDRIVE 本地演示数据")
    parser.add_argument(
        "--username",
        help="向指定的现有账户写入覆盖全部业务功能的演示数据",
    )
    args = parser.parse_args()
    result = seed_full_demo_for_user(args.username) if args.username else seed()
    print(
        "开发演示数据准备完成："
        f"车辆 +{result['created_vehicles']}，"
        f"行驶记录 +{result['created_driving_records']}，"
        f"保养记录 +{result['created_maintenance_records']}。"
    )
    if args.username:
        print(f"数据已写入现有账号：{args.username}")
        print(f"所有新增记录均含标记：{FULL_DEMO_MARKER}")
        return
    print(f"演示账号：{DEMO_USERNAME} / {DEMO_PASSWORD}")
    print("该账号仅用于本地开发演示，请勿用于生产环境。")


if __name__ == "__main__":
    main()
