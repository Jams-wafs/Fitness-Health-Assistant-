from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, Float, ForeignKey, text, JSON, DateTime
from datetime import datetime

class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)


class UserInfo(Base):
    __tablename__ = 'user_info'
    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    full_name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    initial_height: Mapped[float] = mapped_column(Float, nullable=False)
    starting_weight: Mapped[float] = mapped_column(Float, nullable=False)
    initial_bmi: Mapped[float] = mapped_column(Float, nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(10))
    equipments: Mapped[list] = mapped_column(JSON)
    extra_notes: Mapped[str] = mapped_column(String, server_default='Assume health is normal')
    fitness_data: Mapped[list['FitnessData']] = relationship(back_populates='user', cascade='all, delete-orphan')

    date_joined: Mapped[datetime] = mapped_column(DateTime, nullable=False) #make this type datetime


class FitnessData(Base):
    __tablename__ = 'fitness_data'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('user_info.id'))
    user: Mapped['UserInfo'] = relationship(back_populates='fitness_data')
    exercises: Mapped[str] = mapped_column(String, nullable=False)
    current_achievements: Mapped[str] = mapped_column(String, nullable=False)
    current_weight: Mapped[float] = mapped_column(Float, nullable=False)
    height_increase: Mapped[float] = mapped_column(Float, server_default=text('0.0'))
    extra_notes: Mapped[str] = mapped_column(String, server_default='Assume all is normal')

    date: Mapped[str] = mapped_column(String, nullable=False)


class UserDatabase:
    def __init__(self, app):
        self.app = app
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///user.db'
        self.db = db
        self.db.init_app(self.app)

        self.UserInfo = UserInfo
        self.FitnessData = FitnessData

        # Create tables
        with self.app.app_context():
            self.db.create_all()

    # ----entry functions----
    async def add_user(self, new_data: dict) -> None:
        """
        :param new_data: a dictionary containing descriptive user data for registration
        :return: This function performs a simple database entry with the provided data, thus returns None
        """
        new_user = UserInfo(
            first_name=new_data['first_name'],
            last_name=new_data['last_name'],
            full_name=new_data['full_name'],
            initial_height=new_data['initial_height'],
            starting_weight=new_data['starting_weight'],
            gender=new_data['gender'],
            age=new_data['age'],
            date_joined=new_data['date_joined'],
            extra_notes=new_data['extra_notes'],
            initial_bmi=new_data['bmi'],
            equipments=new_data['equipments'],
        )
        with self.app.app_context():
            self.db.session.add(new_user)
            self.db.session.commit()

    async def add_fitness_data(self, new_data: dict, user_id: int) -> None:
        """
        :param user_id: The id for the parent database entry
        :param new_data: a dictionary user progression data regarding their current abilities and stats. This can be updated with new stats as the user progresses.
        :return: This function performs a simple database entry with the provided data, thus returns None
        """
        new_fitness_data = FitnessData(
            user_id=user_id,
            exercises=new_data['exercises'],
            current_achievements=new_data['current_achievements'],
            current_weight=new_data['current_weight'],
            height_increase=new_data['height_increase'],
            extra_notes=new_data['extra_notes'],
            date=new_data['date'],
        )
        with self.app.app_context():
            self.db.session.add(new_fitness_data)
            self.db.session.commit()

    # --- retrieval functions ---
    async def retrieve_user(self, user_name:str) -> object | str:
        with self.app.app_context():
            user = self.db.session.execute(
                db.select(UserInfo).where(UserInfo.full_name == user_name.lower())).scalar()
            if user:
                return user
            else:
                return 'User not found in the database, register user.'

    async def retrieve_fitness_data(self, user_id: int) -> list[object] | str:
        with self.app.app_context():
            user_records = self.db.session.execute(
                db.select(FitnessData).where(FitnessData.user_id == user_id)).scalars().all()
            if len(user_records) > 0:
                return user_records
            else:
                return 'User does not have any existing fitness records. Create new fitness record.'

    async def update_equipment(self, new_equipment:list, user:object):
        with self.app.app_context():
            user.equipments = new_equipment
            self.db.session.commit()


