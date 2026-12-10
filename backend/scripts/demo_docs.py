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
