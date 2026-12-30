"""Intent: Hold the example team."""

from meetplan.team.schemas import Person, Room

ASHA, MEERA, RAVI, TOM, LENA = 1, 2, 3, 4, 5
BANYAN, STUDIO, NEEM, ONLINE = 1, 2, 3, None

PEOPLE = tuple(
    Person(id=number, name=name, time_zone=zone, work_start=start, work_end=end)
    for number, name, zone, start, end in (
        (ASHA, "Asha", "Asia/Kolkata", "09:00", "18:00"),
        (MEERA, "Meera", "Asia/Kolkata", "10:00", "19:00"),
        (RAVI, "Ravi", "Asia/Kolkata", "09:00", "18:00"),
        (TOM, "Tom", "Europe/London", "09:00", "17:00"),
        (LENA, "Lena", "Europe/Berlin", "09:00", "17:00"),
    )
)

ROOMS = (
    Room(id=BANYAN, name="Banyan", seats=8),
    Room(id=STUDIO, name="Studio", seats=12),
    Room(id=NEEM, name="Neem", seats=4),
)
