"""Launch explainers for TornadoWire (spec section 3: ~8 at launch).

Each guide is original text written from the official sources listed
at its foot - NWS and SPC published material only. Figures are the
agencies' own published numbers (EF-scale wind ranges, long-term
averages as NOAA states them), never invented.
"""

GUIDES = [
    {
        "slug": "ef-scale",
        "title": "The Enhanced Fujita (EF) Scale, Explained",
        "description": "What EF0 to EF5 mean: the official wind ranges, "
                       "the damage each rating describes, and why the "
                       "rating is about damage, not a wind measurement.",
        "body": """
<p>Every tornado in the official record carries a rating on the
Enhanced Fujita scale: EF0, EF1, EF2, EF3, EF4 or EF5. The rating is
an estimate of the tornado's strongest winds, worked out after the
fact from the damage it caused. No instrument measures most
tornadoes directly, so trained National Weather Service survey teams
walk the damage path, compare what they find against standard damage
indicators, and assign the rating that best fits.</p>
<h2>The ratings</h2>
<table class="list">
<tr><th>Rating</th><th>Estimated winds</th><th>Typical damage</th></tr>
<tr><td><strong>EF0</strong></td><td>65-85 mph</td><td>Light damage. Branches broken, some shingles and siding peeled, shallow-rooted trees pushed over.</td></tr>
<tr><td><strong>EF1</strong></td><td>86-110 mph</td><td>Moderate damage. Roofs badly stripped, mobile homes overturned or badly damaged, windows broken.</td></tr>
<tr><td><strong>EF2</strong></td><td>111-135 mph</td><td>Considerable damage. Roofs torn off frame houses, large trees snapped or uprooted, mobile homes destroyed.</td></tr>
<tr><td><strong>EF3</strong></td><td>136-165 mph</td><td>Severe damage. Entire stories of well-built houses destroyed, heavy cars lifted, trains overturned.</td></tr>
<tr><td><strong>EF4</strong></td><td>166-200 mph</td><td>Devastating damage. Well-built houses levelled, cars thrown, large objects become missiles.</td></tr>
<tr><td><strong>EF5</strong></td><td>Over 200 mph</td><td>Incredible damage. Strong frame houses swept clean off their foundations, bark stripped from trees, steel-reinforced concrete structures badly damaged.</td></tr>
</table>
<h2>What the rating does and does not say</h2>
<p>The rating describes the single worst damage found anywhere along
the path, not the whole path: an EF3 tornado may have done EF0 damage
for most of its life. A tornado that crosses only open country may
hit nothing solid enough to reveal its strength and be rated low -
or left unrated - however strong its winds were. That is why this
site always shows the rating as the record states it, and why a low
rating on an old, rural tornado is not proof the tornado was weak.</p>
<p>On TornadoWire, ratings from February 2007 onward are EF ratings;
earlier ones are on the original Fujita (F) scale. Our page on
<a href="../f-scale-vs-ef-scale/index.html">F versus EF</a> explains
the difference and why it matters when comparing eras.</p>
""",
        "sources": [
            ("NWS: The Enhanced Fujita Scale",
             "https://www.weather.gov/tae/tae_ef_scale"),
            ("SPC: Enhanced Fujita Scale background",
             "https://www.spc.noaa.gov/faq/tornado/ef-scale.html"),
        ],
    },
    {
        "slug": "watch-vs-warning",
        "title": "Tornado Watch vs. Tornado Warning: The Difference That Matters",
        "description": "A watch means be ready; a warning means act now. "
                       "Who issues each, how long they last, and what to "
                       "do for each one.",
        "body": """
<p>The two alerts sound alike and mean very different things.
Confusing them is common and dangerous, so here is the distinction
exactly as the National Weather Service draws it.</p>
<h2>Tornado Watch: be prepared</h2>
<p>A <strong>tornado watch</strong> means weather conditions are
favourable for tornadoes to form in and near the watch area over the
next several hours. Watches are issued by the Storm Prediction
Center, usually cover parts of several states, and typically last
four to eight hours. A watch is a planning signal: review your
shelter plan, make sure you can receive warnings, secure loose
outdoor items, and keep an eye on the weather. Tornadoes may never
form - many watches end without a single warning.</p>
<h2>Tornado Warning: take action</h2>
<p>A <strong>tornado warning</strong> means a tornado has been
sighted by spotters or indicated by radar, and is occurring or
expected shortly in the warned area. Warnings are issued by local
National Weather Service offices for small areas - parts of a few
counties - and usually last 30 to 60 minutes. A warning is an action
signal: go to your shelter immediately. Do not wait to see the
tornado.</p>
<h2>Tornado Emergency: the rarest, worst wording</h2>
<p>For an especially violent, confirmed tornado bearing down on a
populated area, the NWS may declare a <strong>tornado
emergency</strong> inside a warning. It is the highest-urgency
wording the service uses and means a severe threat to human life is
occurring. Treat it as the most urgent instruction to shelter you
will ever receive.</p>
<p>TornadoWire republishes active watches and warnings on its
<a href="../../alerts/index.html">live warnings page</a>, word for
word from the NWS. We are never the fastest source: in a warning,
follow the NWS and local media directly.</p>
""",
        "sources": [
            ("NWS: Watch vs. Warning explained",
             "https://www.weather.gov/safety/tornado-ww"),
            ("SPC: Storm Prediction Center watches",
             "https://www.spc.noaa.gov/products/watch/"),
        ],
    },
    {
        "slug": "how-ratings-are-assigned",
        "title": "How Tornado Ratings Are Assigned",
        "description": "Damage surveys, damage indicators and degrees of "
                       "damage: how the NWS turns a debris path into an "
                       "EF rating, and why ratings sometimes change.",
        "body": """
<p>A tornado's EF rating is not measured while the tornado is
happening. It is assigned afterwards, by a National Weather Service
damage survey - which is why the rating on a preliminary storm
report is only an estimate, and why TornadoWire labels preliminary
reports as preliminary until the verified record lands.</p>
<h2>The survey</h2>
<p>After a tornado, a survey team from the local NWS office walks or
flies the damage path. For each damaged structure or stand of trees,
they record a <strong>damage indicator</strong> - one of 28 standard
categories in the EF scale documentation, from single-family
residences and mobile homes to schools, transmission towers and
hardwood trees - and a <strong>degree of damage</strong> within that
category, from the first visible damage to total destruction. Each
combination of indicator and degree carries an expected wind speed,
with a range around it. The highest credible wind estimate anywhere
along the path becomes the tornado's rating.</p>
<h2>Why ratings are sometimes surprising</h2>
<ul>
<li><strong>No damage, no rating evidence.</strong> A tornado over
open rangeland may strike nothing rated as a damage indicator. Such
tornadoes can be rated EF0 by default or recorded as unknown
(officially, EF-Unknown), whatever their true strength.</li>
<li><strong>Construction quality counts.</strong> The same winds do
different damage to a well-anchored house and a poorly anchored one.
Surveyors judge the building, not just the debris.</li>
<li><strong>Ratings can be revised.</strong> Aerial surveys, drone
imagery, engineering assessments and satellite views of remote paths
sometimes add damage the ground team could not reach, and the
official record is updated. The Joplin and El Reno tornadoes are
well-known cases where survey work continued for weeks.</li>
<li><strong>One tornado, one rating.</strong> The rating is the peak
estimate for the whole track, even if that intensity covered only a
few hundred yards.</li>
</ul>
<p>Every event page on this site shows the rating exactly as the SPC
Tornado Database records it, with the scale of record - F before
February 2007, EF after - named on the page.</p>
""",
        "sources": [
            ("NWS: Storm damage surveys",
             "https://www.weather.gov/iwx/surveys"),
            ("SPC: EF scale and damage indicators",
             "https://www.spc.noaa.gov/faq/tornado/ef-scale.html"),
        ],
    },
    {
        "slug": "tornado-safety",
        "title": "Tornado Safety: Where to Shelter, Where Never To",
        "description": "The National Weather Service's own safety "
                       "guidance summarised: at home, in a mobile home, "
                       "in a car, at school and outdoors.",
        "body": """
<p>This page summarises the National Weather Service's tornado
safety guidance. It is a summary, not a substitute: the full
official guidance is at
<a href="https://www.weather.gov/safety/tornado">weather.gov/safety/tornado</a>,
and in an actual warning you should follow the NWS and local
officials, not a website.</p>
<h2>At home</h2>
<p>Go to the lowest floor, to a small interior room - a bathroom,
closet or interior hallway - away from windows, doors and outside
walls. A basement or storm cellar is best where one exists. Get
under something sturdy, and cover your head and neck. The goal is as
many walls as possible between you and the outside.</p>
<h2>In a mobile or manufactured home</h2>
<p>Mobile homes are not safe in a tornado, even tied down. Leave for
the nearest sturdy building or designated shelter when a watch is
issued - do not wait for the warning, because you may not have time.
Know your shelter location before storm season starts.</p>
<h2>In a vehicle</h2>
<p>A vehicle is one of the most dangerous places in a tornado. If
you can drive to a sturdy building without driving into the storm's
path, do so. Otherwise, park well away from traffic, keep your
seatbelt on, duck below the windows and cover your head. As a last
resort only, lie flat in a ditch or low spot away from the car and
cover your head. <strong>Never</strong> shelter under a highway
overpass - see our <a href="../tornado-myths/index.html">myths
page</a>.</p>
<h2>At school, work or a large venue</h2>
<p>Follow the building's severe weather plan: interior hallways on
the lowest floor, away from windows and from large free-span roofs
such as gymnasiums and auditoriums. Crouch low and cover your
head.</p>
<h2>Outdoors</h2>
<p>Get inside a sturdy building if at all possible. If not, lying
flat in the lowest available ground and covering your head is the
last-resort option. Avoid trees and vehicles, which become
debris.</p>
<h2>Before any storm</h2>
<p>Have more than one way to receive warnings - a NOAA Weather
Radio, phone alerts, local media - because the warning that matters
may come at 2 a.m. Nighttime tornadoes are a recurring killer
precisely because people sleep through them.</p>
""",
        "sources": [
            ("NWS: Tornado safety (full official guidance)",
             "https://www.weather.gov/safety/tornado"),
            ("Ready.gov: Tornadoes",
             "https://www.ready.gov/tornadoes"),
        ],
    },
    {
        "slug": "tornado-climatology",
        "title": "Tornado Climatology: When and Where Tornadoes Happen",
        "description": "The seasonal march from the Gulf Coast to the "
                       "northern Plains, the daily peak in late "
                       "afternoon, and what the 1950-2025 record "
                       "actually shows.",
        "body": """
<p>Tornadoes have a calendar and a map, and the 1950-2025 official
record draws both clearly. The season opens in late winter along the
Gulf Coast, reaches the southern Plains in March and April, peaks
across the central Plains in May and June, and shifts into the
northern Plains and upper Midwest by midsummer. Fall brings a
smaller secondary season in the Southeast, and the Gulf Coast can
see tornadoes from landfalling tropical systems in late summer. No
state is exempt: the record holds tornadoes in all 50 states, plus
the District of Columbia, Puerto Rico and the US Virgin Islands.</p>
<h2>The shape of the year</h2>
<p>May, June and April are the busiest months, in that order in
the all-time record, and May is the peak. December and January are
the quietest - but "quiet" is relative: the deadliest December day
in the record, December 10, 2021, saw 33 tornadoes kill 72 people
across the mid-South and Ohio Valley, with the outbreak continuing
overnight into December 11. There is no month in which a US tornado
has never occurred.</p>
<h2>The shape of the day</h2>
<p>Tornadoes favour the late afternoon and early evening, when
surface heating peaks; the modal hour in the record is around
5-6 p.m. local time. The most dangerous tornadoes, though, are
disproportionately the ones that break the pattern: tornadoes
between midnight and dawn are far more likely to kill, because
people are asleep, cannot see the storm coming, and may never hear
the warning. The Southeast's winter and nighttime tornadoes are the
deadliest corner of the climatology.</p>
<h2>How many?</h2>
<p>The Storm Prediction Center's long-term average is roughly 1,200
tornadoes a year across the United States in recent decades, but the
year-to-year spread is wide: 2024 recorded 1,805 tornadoes in the
SPC database, while quiet years run near half the average. The
all-time archive total - 73,458 tornadoes from 1950 through 2025 -
is the dataset every page on this site is built from.</p>
<h2>A caveat about trends</h2>
<p>Raw counts rise across the early decades partly because America
got better at seeing tornadoes: storm spotters, Doppler radar and
camera phones mean weak, brief tornadoes that would have gone
unrecorded in 1955 are documented today. Counts of strong tornadoes
(EF2 and above), which were hard to miss in any era, are the more
honest long-run comparison - one reason this site gives strong
tornadoes their own pages.</p>
""",
        "sources": [
            ("SPC: US tornado climatology",
             "https://www.spc.noaa.gov/climo/online/monthly/newm.html"),
            ("NOAA: US tornadoes - the basics",
             "https://www.noaa.gov/jetstream/oceanic/tornadoes"),
        ],
    },
    {
        "slug": "f-scale-vs-ef-scale",
        "title": "F Scale vs. EF Scale: Why Old Ratings Are Not the Same Numbers",
        "description": "The Fujita scale rated tornadoes from 1971; the "
                       "Enhanced Fujita scale replaced it in February "
                       "2007 with recalibrated winds. How to compare "
                       "eras honestly.",
        "body": """
<p>Every rating in the SPC Tornado Database before February 1, 2007
is an <strong>F rating</strong>, on Dr. T. Theodore Fujita's original
1971 scale. Every rating from that date on is an <strong>EF
rating</strong>, on the Enhanced Fujita scale. The two scales share
names - F3 and EF3 look interchangeable - but they are not the same
measurement, and this site always names the scale of record on every
event page.</p>
<h2>What changed</h2>
<p>Fujita's original wind estimates were, by modern engineering
judgement, too high. The F5 band began at 261 mph; the EF5 band
begins just above 200 mph, because surveys showed that the damage
Fujita attributed to 261+ mph winds was actually done by winds
closer to 200 mph. The EF scale also replaced his single damage
description per rating with 28 damage indicators and degrees of
damage, tying each rating to observed damage in specific kinds of
structures and trees. An EF3 and an F3 describe comparable damage -
that was the design goal - but they do not claim the same wind
speed.</p>
<h2>The deeper problem: ratings before 1973</h2>
<p>The F scale did not exist before 1971, and systematic damage
surveys came later still. Ratings for tornadoes from the 1950s and
1960s were assigned retroactively, often from newspaper accounts and
photographs, by Fujita and later by researcher Thomas Grazulis,
whose work underpins much of the early record. Those ratings are
the best estimates available and the official record stands on them
- but they carry more uncertainty than a modern survey, and a
1953 F5 and a 2013 EF5 were not established by the same process.</p>
<h2>What this means for comparisons</h2>
<p>Comparing counts of "F5/EF5 tornadoes" across the whole archive,
as our outbreak and year pages do, is fair as a count of the
record's highest category. Comparing wind claims across the 2007
line is not. When a page on this site says a 1965 tornado was rated
F4, it is reporting the historical record in its own terms - which
is the only honest way to report it.</p>
""",
        "sources": [
            ("SPC: Fujita scale and the EF transition",
             "https://www.spc.noaa.gov/faq/tornado/ef-scale.html"),
            ("NWS: A history of the Fujita scale",
             "https://www.weather.gov/oun/efscale"),
        ],
    },
    {
        "slug": "tornado-myths",
        "title": "Tornado Myths That Get People Killed",
        "description": "Overpasses, opened windows, the southwest "
                       "corner, rivers and 'safe' towns: the myths the "
                       "NWS spends every season correcting.",
        "body": """
<p>Tornado folklore is persistent, and some of it is lethal. These
are the myths the National Weather Service corrects most often,
with what the record actually shows.</p>
<h2>"Shelter under a highway overpass"</h2>
<p><strong>False, and deadly.</strong> An overpass does not protect
you; it exposes you. Wind speeds increase with height above the
ground, the bridge structure funnels debris, and the space beneath
offers no protection from flying wreckage. People have died under
overpasses while their cars were swept away beside them. The NWS
guidance is unambiguous: never shelter under an overpass.</p>
<h2>"Open the windows to equalise pressure"</h2>
<p><strong>False.</strong> Houses do not explode from pressure
differences; tornado damage is done by wind and debris. Opening
windows wastes the seconds you should spend getting to shelter -
and once the wind arrives, broken glass is one more hazard inside
the house.</p>
<h2>"The southwest corner of the basement is safest"</h2>
<p><strong>Outdated.</strong> The idea rested on most tornadoes
arriving from the southwest. Debris, however, falls and is thrown
in every direction, and the corner under the heaviest part of the
house can be the worst spot when the house shifts. Modern guidance:
the lowest floor, an interior room, as many walls between you and
the outside as possible - whichever corner that is.</p>
<h2>"Rivers, lakes and hills protect a town"</h2>
<p><strong>False.</strong> Tornadoes have crossed the Mississippi
River, climbed ridges and struck towns beside lakes throughout the
record. Terrain can influence a storm at the margins; it is not a
shield, and no town's history of luck changes its risk.</p>
<h2>"That town has never been hit, so it won't be"</h2>
<p><strong>False.</strong> The archive is full of first times.
Waco, Joplin, Moore, Hackleburg - each had tornadoes in its record
before its worst day, and plenty of towns met their first recorded
tornado at EF3 or stronger. A clean history usually means a short
or lucky one.</p>
<h2>"You can outrun a tornado in a car"</h2>
<p><strong>Sometimes true, usually a trap.</strong> Tornado paths
are erratic, traffic jams form instantly on escape routes, and a
tornado's wind field extends well beyond the visible funnel. If a
sturdy building is reachable without crossing the storm's path, go;
otherwise the vehicle guidance on our
<a href="../tornado-safety/index.html">safety page</a> applies.</p>
""",
        "sources": [
            ("NWS: Tornado myths and facts",
             "https://www.weather.gov/safety/tornado"),
            ("SPC: Tornado FAQ - safety myths",
             "https://www.spc.noaa.gov/faq/tornado/"),
        ],
    },
    {
        "slug": "tornado-alley-and-dixie-alley",
        "title": "Tornado Alley and Dixie Alley: Two Different Kinds of Risk",
        "description": "The Plains get the most tornadoes; the "
                       "Southeast gets the deadliest ones. Why the two "
                       "alleys differ, in the record's own numbers.",
        "body": """
<p><strong>Tornado Alley</strong> - the central and southern Plains,
especially Texas, Oklahoma and Kansas - holds the archive's biggest
numbers. Texas alone accounts for 9,610 of the 73,458 tornadoes in
the 1950-2025 record, ahead of Kansas (4,582) and Oklahoma (4,484).
The Plains recipe is textbook: Gulf moisture, dry air off the high
plains and Mexico, and strong spring jet-stream winds stacked on
top of each other. Plains tornadoes are also the most visible -
chased, filmed and surveyed in open country, often in daylight.</p>
<h2>Dixie Alley: fewer tornadoes, more deaths</h2>
<p>The Southeast - Mississippi, Alabama, Tennessee and their
neighbours - is often called <strong>Dixie Alley</strong>, and its
risk profile is different in ways that compound:</p>
<ul>
<li><strong>Season:</strong> the Southeast's season runs earlier and
longer, with a strong late-fall and winter component, when nights
are long.</li>
<li><strong>Time of day:</strong> a larger share of Dixie Alley
tornadoes strike at night, when warnings are missed.</li>
<li><strong>Terrain and visibility:</strong> hills, trees and rain
hide tornadoes that on the Plains would be visible for miles.</li>
<li><strong>Housing:</strong> the Southeast has the nation's highest
share of mobile and manufactured homes, the most dangerous place to
be in a tornado.</li>
<li><strong>Speed:</strong> Southeast storms often move at 45-60
mph, cutting the time between warning and impact.</li>
</ul>
<p>The deadliest single tornado in the modern record, the EF5 that
struck Joplin, Missouri on May 22, 2011 (158 deaths), was a Plains
event; but the deadliest outbreak day, April 27, 2011 (319 deaths
in the official record), did most of its killing in Alabama and
Mississippi, and the
deadliest state in the archive overall is Alabama's combination of
strong tornadoes and vulnerable housing. The archive does not rank
risk by count alone, and neither should you: a county's page on this
site shows its strongest and deadliest tornadoes alongside its
total, because the total is the least frightening number on it.</p>
""",
        "sources": [
            ("SPC: Tornado database and state statistics",
             "https://www.spc.noaa.gov/wcm/"),
            ("NWS Birmingham: Dixie Alley background",
             "https://www.weather.gov/bmx/event_04272011"),
        ],
    },
]
