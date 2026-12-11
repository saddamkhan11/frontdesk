"""Text of the FICTIONAL demo documents. Each inner list item = one PDF page.

Topics are placed on known pages so the RAG evaluation can check that the
right page is retrieved (e.g. repair responsibility is on Bylaws page 3).
Plain ASCII only, because the built-in PDF fonts can't draw Urdu script.
"""

GULSHAN_BYLAWS = [
    """GULSHAN HEIGHTS RESIDENTS SOCIETY - BYLAWS 2023
Block A and Block B, Gulshan-e-Iqbal, Karachi. Adopted by the General Body on 5 March 2023.

Section 1 - General
These bylaws apply to all owners and tenants of the 40 flats of Gulshan Heights (Block A and Block B).
The Managing Committee is responsible for running the building and enforcing these bylaws.

Section 2 - Monthly Maintenance Fee
Every flat shall pay a monthly maintenance fee of Rs 5,000. The fee is due by the 10th of each month.
The maintenance fee covers security guards, electricity of common areas, lift maintenance,
cleaning of stairs and corridors, and running the water pump. Tenants pay the fee unless the owner
informs the committee in writing that the owner will pay.""",

    """Section 3 - Late Payment and Defaulters
If the maintenance fee is not paid by the 10th of the month, a late fee of Rs 500 is added to the bill.
If a flat does not pay for three months in a row, the flat number will be displayed on the notice board
and the committee may suspend the flat's parking sticker until all dues are cleared.
Payments can be made by bank transfer to the society account or in cash to the Treasurer,
who must issue a signed receipt for every cash payment.""",

    """Section 4 - Repairs and Maintenance Responsibility
4.1 Inside the flat: All repairs inside a flat are the responsibility of the flat owner at their own cost.
This includes taps, kitchen and bathroom plumbing, leaking pipes inside the flat, flat wiring, switches,
doors, windows, and seepage caused by the flat's own fittings. The committee keeps a list of approved
technicians that residents may call, but the resident pays the technician directly.
4.2 Common areas: The society is responsible for repairs in common areas at no cost to residents.
Common areas include lifts, stairs, corridors, the underground and overhead water tanks, main water risers
and pipelines, the water pump, the main gate, common lights and the boundary wall.
Complaints about common areas are assigned to the society's technicians by the committee.
4.3 Seepage coming from a main riser line is the society's responsibility.""",

    """Section 5 - Parking
Each flat is allotted one car parking slot. A second car may be parked only if space is available,
for a charge of Rs 1,000 per month. Visitors may park near the main gate for a maximum of 4 hours.
No vehicle may be parked in front of the fire exit or the generator room.
Motorcycles must be parked in basement area B. Every car must display a valid society parking sticker.""",

    """Section 6 - Water Supply and Water Tanker Policy
The building receives KWSC line water which is stored in the underground tank and pumped to the
overhead tank. Pump timings are 6 am to 9 am and 6 pm to 9 pm.
When line water is short, only the committee orders water tankers. The cost of committee tankers is
shared equally by all occupied flats and added to the next month's maintenance bill.
Residents must not empty private tankers into the common underground tank without committee approval.
Wasting water, such as washing cars with a pipe, is not allowed during shortage periods.""",

    """Section 7 - Renovation, Pets and Noise
Renovation work inside flats is allowed from 10 am to 6 pm, Monday to Saturday, after informing the
committee in writing. The flat owner must remove all debris at their own cost.
Pets are allowed as long as they are not a nuisance; dogs must be on a leash in all common areas.
Quiet hours are from 11 pm to 7 am.

Section 8 - Committee and Meetings
The Managing Committee has 7 members elected every two years by the General Body.
The committee meets at least once every two months and records minutes of every meeting.
A General Body meeting is held every quarter. Quorum for a General Body meeting is one third of flats.""",
]

GULSHAN_MINUTES_AUG = [
    """GULSHAN HEIGHTS - MINUTES OF COMMITTEE MEETING
Date: 12 August 2026. Venue: Community hall, Block A ground floor.
Present: President (A-101), Secretary (B-201), Treasurer (A-302) and 4 committee members.

Item 1 - Water tanker charges
Due to the continuing KWSC water shortage, the committee ordered 18 tankers in July.
Decision: From September 2026 to December 2026 every flat will pay a fixed water tanker charge of
Rs 1,200 per month, added to the monthly maintenance bill, instead of splitting each tanker bill
separately. The committee will review this charge in the December 2026 meeting.
The decision was approved unanimously.""",

    """Item 2 - Lift maintenance contract
The annual lift maintenance contract was awarded to Karachi Lift Services for Rs 240,000 per year,
covering both lifts of Block A and Block B, with monthly servicing and a 24-hour emergency call-out.

Item 3 - CCTV cameras
The committee approved 8 new CCTV cameras for the parking area, main gate and stairs with a budget
of Rs 150,000. Installation is to be completed by the end of September 2026.

Item 4 - Any other business
Residents complained about stray cats in the basement; the cleaning staff will block the openings.
Next meeting: 10 October 2026.""",
]

GULSHAN_MINUTES_OCT = [
    """GULSHAN HEIGHTS - MINUTES OF COMMITTEE MEETING
Date: 10 October 2026. Venue: Community hall, Block A ground floor.
Present: President (A-101), Secretary (B-201), Treasurer (A-302) and 3 committee members.

Item 1 - Maintenance fee increase
Because of the increase in electricity tariffs for common areas and lifts, the committee decided to
increase the monthly maintenance fee from Rs 5,000 to Rs 5,500 from January 2027.
Approved by majority vote (5 in favour, 1 against).

Item 2 - Generator fuel charges
From November 2026 a generator fuel charge of Rs 300 per flat per month will be added to the bill
to run the lifts and the water pump during load shedding.""",

    """Item 3 - Parking stickers
New parking stickers will be issued to all flats by 31 October 2026. After 15 November 2026 cars
without a valid sticker will not be allowed into the parking area.

Item 4 - Underground tank cleaning
The underground water tank will be cleaned on the second Sunday of November 2026. Water supply will be
shut off from 10 am to 4 pm on that day. Residents should store water the night before.

Item 5 - Overdue complaints
The committee asked the Secretary to follow up with technicians on all urgent complaints older than
3 days, and to report at the next meeting.""",
]

CLIFTON_BYLAWS = [
    """CLIFTON TOWERS OWNERS ASSOCIATION - RULES 2024
Block 5, Clifton, Karachi.

Rule 1 - Maintenance charges
The monthly maintenance charge is Rs 12,000 per apartment, payable by the 5th of each month.
A late fee of Rs 1,000 applies after the 5th.

Rule 2 - Pets
No pets of any kind are allowed in Clifton Towers.""",

    """Rule 3 - Water
Each apartment arranges and pays for its own water tankers. The association does not share tanker costs.

Rule 4 - Parking
Each apartment has two covered parking slots. Visitor parking is on the ground floor only.

Rule 5 - Repairs
All plumbing, including common risers, is handled by the association's contractor; residents
pay only for fixtures inside the apartment.""",
]


# ============================================================================
# Rahat Residency (Federal B Area) - a fuller, realistic third demo building.
# Used by scripts/seed_rahat.py. Still FICTIONAL: names, numbers and decisions are made up.
# ============================================================================
RAHAT_BYLAWS = [
    """RAHAT RESIDENCY OWNERS ASSOCIATION - BYLAWS 2022
Block 7, Federal B Area, Karachi. 48 flats in Block A, Block B and Block C (4 floors, 4 flats per floor).
Adopted by the General Body on 16 January 2022. Registered with the Registrar of Societies, Sindh.

Section 1 - Managing Committee
The Managing Committee has five members: President, General Secretary, Treasurer and two members.
It is elected every two years at the Annual General Meeting (AGM) held in January.
A committee meeting needs at least three members present (quorum). Decisions are made by majority vote.
The minutes of every meeting are shared in the residents WhatsApp group and kept in this system.""",

    """Section 2 - Monthly Maintenance Charges
2.1 Every flat pays a monthly maintenance charge of Rs 4,500, due by the 7th of each month.
2.2 The charge covers: two security guards (day and night), electricity of common areas and the water pump,
lift service contract, sweeper salary, cleaning of the underground and overhead tanks twice a year,
and a contribution of Rs 500 per flat to the Sinking Fund for major repairs.
2.3 Payment by bank transfer to the association account or in cash to the Treasurer against a printed receipt.
2.4 A late fee of Rs 300 is charged if the payment is received after the 15th of the month.
2.5 A flat with dues pending for more than 3 months loses its generator connection until dues are cleared,
after one written notice.""",

    """Section 3 - Repairs and Responsibility
3.1 Repairs inside a flat (taps, geysers, flat wiring, doors, tiles) are paid by the flat owner.
3.2 Common areas (stairs, corridors, roof, lifts, main water lines, boundary wall, gate) are maintained
by the association from the maintenance fund.
3.3 Seepage: if water leaks into a flat from the flat above, the owner of the upper flat must repair the
cause within 7 days of being informed. If not repaired, the committee may get it repaired and recover the cost.
3.4 Major repairs costing more than Rs 100,000 need approval of the General Body or a special meeting.
3.5 Renovation work with drilling or hammering is allowed only from 10 am to 6 pm, Monday to Saturday.
Construction material may not be stored in corridors or stairs for more than 24 hours.""",

    """Section 4 - Water, Electricity and Generator
4.1 KWSC water is shared through the underground tank. When KWSC supply is short, the committee orders
water tankers and divides the cost equally among all flats.
4.2 Each flat has its own K-Electric meter and pays its own bill. Common area electricity is paid by the association.
4.3 The building generator runs the lifts, water pump, corridor lights and one light and fan point per flat
during load shedding. A separate generator charge (fuel) may be decided by the committee each quarter.
4.4 Residents must not connect heavy appliances such as ACs, geysers or irons to the generator line.

Section 5 - Parking
5.1 Each flat gets one car parking space with a parking sticker. A second car may park only in visitor spaces
after 9 pm. Motorbikes park in the marked bike area near the gate.
5.2 Visitor cars may park for up to 4 hours. Cars blocking the gate or ramp may be towed at the owner's cost.""",

    """Section 6 - Tenants and Security
6.1 Owners who rent out their flat must submit the tenant's CNIC copy, police verification (tenant registration
form from the local police station) and a copy of the rent agreement to the committee before the tenant moves in.
6.2 Owners remain responsible for their tenant's maintenance dues.
6.3 Guards keep a visitor register. Delivery riders are not allowed above the ground floor after 11 pm.
6.4 Shifting of furniture (moving in or out) is allowed from 9 am to 8 pm only, with one day's notice to the guard.

Section 7 - General Rules
7.1 Garbage must be kept in closed bags at the collection point by 10 am. Throwing garbage from balconies is fined Rs 1,000.
7.2 Pets are allowed inside flats. Pets must be on a leash in common areas and owners must clean up after them.
7.3 The rooftop is common property. Installing private solar panels or water tanks on the roof needs written
permission from the committee, and the space is given on a first come basis.
7.4 Disputes between residents are first heard by the committee. Its decision may be appealed at the next General Body meeting.""",
]

RAHAT_MINUTES_SEP = [
    """RAHAT RESIDENCY - MINUTES OF MANAGING COMMITTEE MEETING
Date: 14 September 2026. Venue: Ground floor community room, Block B.
Present: President Tariq Mehmood (C-401), General Secretary Nadia Farooq (A-104), Treasurer Usman Ghani (B-202),
members Faisal Iqbal (C-103) and Rubina Khalid (A-303). Quorum complete.

Item 1 - Generator fuel charge
Diesel prices have increased and load shedding in Federal B Area is 4 to 6 hours a day.
Decision: From October 2026, a generator fuel charge of Rs 800 per flat per month will be added to the
maintenance bill, so the total monthly bill is Rs 5,300. The charge will be reviewed in January 2027. Approved 4 to 1.

Item 2 - Lift repair, Block C
The Block C lift motor needs rewinding. Quotation from Al-Madina Lift Services: Rs 185,000.
Decision: Approved, to be paid from the Sinking Fund because the cost is above Rs 100,000 and the
General Body approved repairs of the lifts in the last AGM. Work to be completed by 15 October 2026.""",

    """Item 3 - CCTV cameras
Residents requested cameras after two motorbike thefts in August.
Decision: 8 CCTV cameras will be installed at the gate, parking and each block entrance. Budget Rs 160,000
from the Sinking Fund. Faisal Iqbal will get three quotations.

Item 4 - Defaulters
11 flats have dues pending for more than 2 months. Decision: The Treasurer will send polite reminders through
the system. Flats with more than 3 months pending will get a written notice under Bylaws Section 2.5.

Item 5 - Next meeting: second Sunday of November 2026.""",
]

RAHAT_MINUTES_NOV = [
    """RAHAT RESIDENCY - MINUTES OF MANAGING COMMITTEE MEETING
Date: 8 November 2026. Venue: Ground floor community room, Block B.
Present: President Tariq Mehmood, General Secretary Nadia Farooq, Treasurer Usman Ghani, member Faisal Iqbal.
Absent: Rubina Khalid (informed). Quorum complete.

Item 1 - Follow up from September
The Block C lift repair was completed on 12 October 2026 for Rs 185,000. CCTV: lowest quotation of
Rs 148,000 from SecureVision Karachi was accepted. Installation is scheduled for the first week of December 2026.

Item 2 - Water shortage
KWSC supply has been irregular since October. The association ordered 22 tankers in October at Rs 4,500 each.
Decision: The tanker cost will be divided equally and charged once: Rs 2,100 per flat, added to the
December 2026 bill. A request letter will be sent to the KWSC office in Federal B Area.""",

    """Item 3 - Rooftop solar
Five flat owners asked for permission to install solar panels on the Block A roof.
Decision: Permission granted under Bylaws Section 7.3 for up to 5 flats on Block A roof, each limited to 6 panels.
The panels must be fixed on proper stands without drilling into the roof waterproofing.

Item 4 - Fumigation
Termite and cockroach fumigation of stairs, ducts and basement on Sunday 13 December 2026, 9 am to 1 pm.
Residents should keep windows on the duct side closed. Cost Rs 35,000 from the maintenance fund.

Item 5 - Guard salary
The guard salary increases from Rs 32,000 to Rs 37,000 per month (the new minimum wage) from November 2026.
No increase in maintenance charges for now. The Treasurer will review the budget at the AGM in January 2027.""",
]

RAHAT_NOTICE_DEC = [
    """RAHAT RESIDENCY - NOTICE TO ALL RESIDENTS
Date: 1 December 2026

1. Water supply shutdown: The underground tank will be cleaned on Saturday 12 December 2026.
Water supply will be off from 9 am to 5 pm. Please store water the night before.

2. Fumigation: Sunday 13 December 2026, 9 am to 1 pm. Keep duct windows closed and keep children and pets
away from stairs during this time.

3. December bill: Rs 5,300 monthly charge plus a one-time water tanker charge of Rs 2,100 = Rs 7,400 per flat,
due by 7 December 2026 (decision of the 8 November 2026 meeting).

4. CCTV installation in the first week of December. Workers will need access to the parking and block entrances.

5. Annual General Meeting: Sunday 17 January 2027 at 11 am, community room. Committee elections will be held.

- General Secretary, Rahat Residency Owners Association""",
]
