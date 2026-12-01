
import streamlit as st
import sqlite3
from pathlib import Path
from datetime import date, datetime, timedelta
import re
import urllib.parse

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="Fixora",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="collapsed"
)

DB_PATH = Path(__file__).parent / "database" / "fixora.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# ---------------- DATABASE ----------------

def get_db():
    return sqlite3.connect(DB_PATH)

def setup_database():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS professionals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                phone TEXT DEFAULT '',
                email TEXT DEFAULT ''
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                service TEXT NOT NULL,
                category TEXT NOT NULL,
                address TEXT NOT NULL,
                booking_date TEXT NOT NULL,
                booking_time TEXT NOT NULL,
                problem TEXT NOT NULL,
                professional_id INTEGER,
                status TEXT DEFAULT 'New',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (professional_id)
                    REFERENCES professionals(id)
            )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM professionals"
        ).fetchone()[0]

        if count == 0:
            conn.executemany("""
                INSERT INTO professionals (name, category, phone)
                VALUES (?, ?, ?)
            """, [
                # Add each professional's real WhatsApp number later.
                # Use country code + number, digits only, e.g. 91XXXXXXXXXX.
                ("Fixora Plumbing Team", "Plumbing", ""),
                ("Fixora Electrical Team", "Electrician", "")
            ])
        else:
            # Keep existing professional records and ensure the demo teams exist.
            conn.execute("""
                INSERT OR IGNORE INTO professionals (name, category, phone)
                VALUES (?, ?, ?)
            """, ("Fixora Plumbing Team", "Plumbing", ""))
            conn.execute("""
                INSERT OR IGNORE INTO professionals (name, category, phone)
                VALUES (?, ?, ?)
            """, ("Fixora Electrical Team", "Electrician", ""))

setup_database()

# ---------------- SERVICES ----------------

SERVICES = {
    "Tap Repair": {
        "category": "Plumbing",
        "icon": "🚰",
        "description": "Repair leaking or damaged taps."
    },
    "Pipe Leakage Repair": {
        "category": "Plumbing",
        "icon": "🔧",
        "description": "Find and repair leaking water pipes."
    },
    "Washbasin Installation": {
        "category": "Plumbing",
        "icon": "🚿",
        "description": "Professional washbasin installation."
    },
    "Drainage Repair": {
        "category": "Plumbing",
        "icon": "🛠️",
        "description": "Resolve blocked or damaged drainage."
    },
    "Fan Installation": {
        "category": "Electrician",
        "icon": "🌀",
        "description": "Install or replace ceiling fans."
    },
    "Light Installation": {
        "category": "Electrician",
        "icon": "💡",
        "description": "Install lights and lighting fixtures."
    },
    "Switchboard Repair": {
        "category": "Electrician",
        "icon": "🔌",
        "description": "Repair faulty switches and sockets."
    },
    "Wiring Repair": {
        "category": "Electrician",
        "icon": "⚡",
        "description": "Inspect and repair electrical wiring."
    }
}

# ---------------- WHATSAPP HELPERS ----------------

def make_whatsapp_url(phone, message):
    """Create a WhatsApp click-to-chat URL. No message is sent automatically."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 10:
        digits = "91" + digits
    if len(digits) < 10:
        return None
    return "https://wa.me/" + digits + "?text=" + urllib.parse.quote(message)

def make_sms_url(phone, message):
    """Open the device SMS app with a prefilled message; user must tap Send."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 10:
        digits = "91" + digits
    if len(digits) not in (10, 12):
        return None
    return "sms:" + digits + "?body=" + urllib.parse.quote(message)

def booking_whatsapp_message(booking):
    return (
        f"New Fixora booking request FX-{booking['id']}\n"
        f"Customer: {booking['customer_name']}\n"
        f"Customer phone: {booking['customer_phone']}\n"
        f"Service: {booking['service']}\n"
        f"Address: {booking['address']}\n"
        f"Date: {booking['booking_date']}\n"
        f"Time: {booking['booking_time']}\n"
        f"Problem: {booking['problem']}\n"
        "Please contact the customer to confirm availability."
    )

# ---------------- DESIGN ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Poppins', sans-serif;
}

.stApp {
    background: #F8F7FC;
}

.block-container {
    max-width: 1050px;
    padding-top: 1.5rem;
}

.brand {
    color: #7041C7;
    font-size: 34px;
    font-weight: 800;
    letter-spacing: -1px;
}

.tagline {
    color: #77718A;
    font-size: 11px;
    letter-spacing: 2px;
}

.hero {
    background: linear-gradient(120deg,#7041C7,#9A72E8);
    padding: 32px;
    border-radius: 22px;
    color: white;
    margin: 20px 0;
}

.hero h1 {
    color: white;
    font-size: 30px;
    font-weight: 800;
}

.hero p {
    color: #F0E9FF;
}

.service-card {
    background: white;
    border: 1px solid #EEE9F7;
    border-radius: 17px;
    padding: 18px;
    margin-bottom: 10px;
}

.stButton > button {
    background: #7041C7;
    color: white;
    border: none;
    border-radius: 11px;
    font-weight: 600;
}

.stButton > button:hover {
    background: #5830A5;
    color: white;
}

.footer {
    text-align: center;
    color: #918AA0;
    padding: 25px;
    font-size: 12px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- SESSION STATE ----------------

defaults = {
    "logged_in": False,
    "customer_name": "",
    "customer_phone": "",
    "selected_service": "",
    "page": "Home"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ---------------- LOGIN PAGE ----------------

def login_page():
    st.markdown("""
    <div style="text-align:center;padding-top:35px">
        <div class="brand">FIXORA 🔧</div>
        <div class="tagline">YOUR HOME. OUR EXPERTISE.</div>
        <h2 style="color:#302A40;margin-top:35px">
            Welcome to Fixora!
        </h2>
        <p style="color:#77718A">
            Your trusted home repair partner.
        </p>
    </div>
    """, unsafe_allow_html=True)

    with st.form("login_form"):
        st.subheader("Login / Create account")

        name = st.text_input(
            "Full name",
            placeholder="Enter your name"
        )

        phone = st.text_input(
            "Mobile number",
            placeholder="Enter your 10-digit number",
            max_chars=10
        )

        submitted = st.form_submit_button(
            "Continue",
            use_container_width=True
        )

        if submitted:
            if not name.strip():
                st.error("Please enter your name.")
            elif not phone.isdigit() or len(phone) != 10:
                st.error("Enter a valid 10-digit mobile number.")
            else:
                st.session_state.customer_name = name.strip()
                st.session_state.customer_phone = phone
                st.session_state.logged_in = True
                st.session_state.page = "Home"
                st.rerun()

    st.markdown("""
    <div class="footer">
        By continuing, you agree to use Fixora's services responsibly.
    </div>
    """, unsafe_allow_html=True)

# ---------------- CUSTOMER HOME ----------------

def home_page():
    st.markdown("""
    <div class="brand">FIXORA 🔧</div>
    <div class="tagline">YOUR HOME. OUR EXPERTISE.</div>
    <div class="hero">
        <h1>Home repairs, made easy.</h1>
        <p>Trusted plumbing and electrical services at your doorstep.</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Hello, " + st.session_state.customer_name + " 👋")
    st.write("What service do you need today?")

    search = st.text_input(
        "Search",
        placeholder="Search tap repair, fan installation..."
    )

    category = st.radio(
        "Choose a category",
        ["All", "Plumbing", "Electrician"],
        horizontal=True
    )

    for service, details in SERVICES.items():
        if category != "All" and details["category"] != category:
            continue

        if search and search.lower() not in service.lower():
            continue

        st.markdown(f"""
        <div class="service-card">
            <h3>{details['icon']} {service}</h3>
            <p style="color:#77718A">{details['description']}</p>
            <small style="color:#7041C7;font-weight:600">
                {details['category']}
            </small>
        </div>
        """, unsafe_allow_html=True)

        if st.button("View details & Book Now", key=service,
                     use_container_width=True):
            st.session_state.selected_service = service
            st.session_state.page = "Service details"
            st.rerun()

# ---------------- SERVICE DETAILS & BOOKING ----------------

def get_available_slots(professional_id, selected_date):
    """Return slots not already reserved for this professional and date."""
    all_slots = ["09:00", "11:00", "13:00", "15:00", "17:00"]
    with get_db() as conn:
        rows = conn.execute("""
            SELECT booking_time
            FROM bookings
            WHERE professional_id = ?
              AND booking_date = ?
              AND status != 'Rejected'
        """, (professional_id, selected_date.isoformat())).fetchall()
    booked = {row[0] for row in rows}
    return [slot for slot in all_slots if slot not in booked]


def get_available_dates(professional_id, days_ahead=60):
    """Only show dates that still have at least one free slot."""
    available = []
    today = date.today()
    for offset in range(days_ahead):
        candidate = today + timedelta(days=offset)
        if get_available_slots(professional_id, candidate):
            available.append(candidate)
    return available


def format_slot(slot):
    hour, minute = map(int, slot.split(":"))
    start = datetime.strptime(slot, "%H:%M")
    end = start + timedelta(hours=2)
    return f"{start.strftime('%I:%M %p').lstrip('0')} – {end.strftime('%I:%M %p').lstrip('0')}"


def service_page():
    service = st.session_state.selected_service

    if service not in SERVICES:
        st.session_state.page = "Home"
        st.rerun()

    details = SERVICES[service]

    st.button("← Back to Home",
              on_click=lambda: setattr(st.session_state, "page", "Home"))

    st.markdown(f"""
    <div class="service-card">
        <h1>{details['icon']} {service}</h1>
        <p>{details['description']}</p>
        <p style="color:#7041C7;font-weight:700">
            {details['category']} service
        </p>
    </div>
    """, unsafe_allow_html=True)

    category = details["category"]
    with get_db() as conn:
        professional = conn.execute("""
            SELECT id, name FROM professionals
            WHERE category = ?
            ORDER BY id LIMIT 1
        """, (category,)).fetchone()

    if professional is None:
        st.error("No professional is registered for this service yet.")
        return

    professional_id, professional_name = professional
    st.subheader("Choose your booking day and time")
    st.caption(f"Assigned service team: {professional_name}")
    st.caption("Working hours: 9:00 AM–7:00 PM · Two-hour slots")

    available_dates = get_available_dates(professional_id)
    if not available_dates:
        st.warning("No booking dates are currently available in the next 60 days.")
        return

    selected_date = st.selectbox(
        "Choose an available day",
        options=available_dates,
        format_func=lambda d: d.strftime("%A, %d %B %Y"),
        key=f"booking_date_{service}"
    )

    available_slots = get_available_slots(professional_id, selected_date)
    if not available_slots:
        st.warning("That day has just become fully booked. Please choose another day.")
        st.rerun()

    selected_slot = st.selectbox(
        "Choose an available time slot",
        options=available_slots,
        format_func=format_slot,
        key=f"booking_slot_{service}_{selected_date.isoformat()}"
    )

    st.success(f"Available: {selected_date.strftime('%A, %d %B')} · {format_slot(selected_slot)}")

    st.subheader("Your details")
    with st.form("booking_form"):
        customer = st.text_input(
            "Customer name",
            value=st.session_state.customer_name
        )
        phone = st.text_input(
            "Mobile number",
            value=st.session_state.customer_phone,
            max_chars=10
        )
        address = st.text_area(
            "Complete service address",
            placeholder="House number, street, area, city and PIN code"
        )
        problem = st.text_area(
            "Describe the problem",
            placeholder="Explain what needs to be repaired..."
        )
        confirm = st.form_submit_button("BOOK NOW", use_container_width=True)

    if confirm:
        if not customer.strip():
            st.error("Enter your name.")
        elif not phone.isdigit() or len(phone) != 10:
            st.error("Enter a valid 10-digit mobile number.")
        elif not address.strip():
            st.error("Enter your complete address.")
        elif not problem.strip():
            st.error("Describe the repair problem.")
        else:
            booking_id = None
            slot_was_taken = False
            # BEGIN IMMEDIATE serializes competing writes. The slot is checked
            # again inside the transaction to prevent simultaneous double bookings.
            with get_db() as conn:
                conn.execute("BEGIN IMMEDIATE")
                already_booked = conn.execute("""
                    SELECT id FROM bookings
                    WHERE professional_id = ?
                      AND booking_date = ?
                      AND booking_time = ?
                      AND status != 'Rejected'
                    LIMIT 1
                """, (professional_id, selected_date.isoformat(), selected_slot)).fetchone()

                if already_booked:
                    slot_was_taken = True
                else:
                    cursor = conn.execute("""
                        INSERT INTO bookings (
                            customer_name, customer_phone, service, category,
                            address, booking_date, booking_time, problem,
                            professional_id
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        customer.strip(), phone, service, category,
                        address.strip(), selected_date.isoformat(), selected_slot,
                        problem.strip(), professional_id
                    ))
                    booking_id = cursor.lastrowid

            if slot_was_taken:
                st.error("Sorry, another customer just booked that slot. Please choose another available slot.")
                st.rerun()
            elif booking_id is not None:
                st.session_state.last_booking = booking_id
                st.session_state.customer_name = customer.strip()
                st.session_state.customer_phone = phone
                st.session_state.page = "Booking success"
                st.rerun()

# ---------------- BOOKING SUCCESS ----------------

def success_page():
    booking_id = st.session_state.get("last_booking")

    st.success("Your booking request has been submitted!")

    with get_db() as conn:
        row = conn.execute("""
            SELECT
                b.id, b.customer_name, b.customer_phone, b.service,
                b.address, b.booking_date, b.booking_time, b.problem,
                p.name, p.phone
            FROM bookings b
            LEFT JOIN professionals p ON p.id = b.professional_id
            WHERE b.id = ?
        """, (booking_id,)).fetchone()

    if not row:
        st.error("We could not find this booking. Please check My bookings.")
        return

    booking = {
        "id": row[0],
        "customer_name": row[1],
        "customer_phone": row[2],
        "service": row[3],
        "address": row[4],
        "booking_date": row[5],
        "booking_time": row[6],
        "problem": row[7],
    }
    professional_name = row[8] or "Fixora professional"
    professional_phone = row[9] or ""

    st.markdown(f"""
    <div class="service-card">
        <h2>🎉 Booking request received</h2>
        <p>Your booking reference:</p>
        <h1 style="color:#7041C7">FX-{booking_id}</h1>
        <p>Assigned team: <b>{professional_name}</b></p>
        <p>Your request is awaiting professional acceptance. It is not confirmed yet.</p>
    </div>
    """, unsafe_allow_html=True)

    whatsapp_url = make_whatsapp_url(
        professional_phone,
        booking_whatsapp_message(booking)
    )
    if whatsapp_url:
        st.link_button(
            "Notify professional on WhatsApp",
            whatsapp_url,
            use_container_width=True
        )
        st.caption("WhatsApp will open with the message prepared. Review it and tap Send.")
    else:
        st.warning(
            "This professional does not have a contact number saved yet. "
            "Add their real number in Professional Inbox before using messaging."
        )

    sms_url = make_sms_url(
        professional_phone,
        booking_whatsapp_message(booking)
    )
    if sms_url:
        st.link_button(
            "Prepare booking SMS",
            sms_url,
            use_container_width=True
        )
        st.caption("Your device's SMS app will open with the message prepared. Review it and tap Send. SMS charges depend on your mobile plan.")

    if st.button("Back to Home", use_container_width=True):
        st.session_state.page = "Home"
        st.rerun()


# ---------------- MY BOOKINGS ----------------

def my_bookings():
    st.subheader("My bookings")

    with get_db() as conn:
        rows = conn.execute("""
            SELECT id, service, booking_date, booking_time, status
            FROM bookings
            WHERE customer_phone = ?
            ORDER BY id DESC
        """, (st.session_state.customer_phone,)).fetchall()

    if not rows:
        st.info("You haven't made any bookings yet.")
        return

    for row in rows:
        st.markdown(f"""
        <div class="service-card">
            <b>Booking FX-{row[0]}</b>
            <h3>{row[1]}</h3>
            <p>Date: {row[2]} | Time: {row[3]}</p>
            <p>Status: {row[4]}</p>
        </div>
        """, unsafe_allow_html=True)

# ---------------- PROFESSIONAL INBOX ----------------

def professional_inbox():
    st.subheader("🛠️ Professional booking inbox")
    st.caption("Development preview: this is a demonstration inbox.")

    with get_db() as conn:
        professionals = conn.execute("""
            SELECT id, name, category, phone
            FROM professionals
            ORDER BY id
        """).fetchall()

    if not professionals:
        st.info("No professionals registered.")
        return

    selected = st.selectbox(
        "Select professional account",
        professionals,
        format_func=lambda p: f"{p[1]} – {p[2]}"
    )

    st.caption("Add the professional's mobile number for WhatsApp and SMS, including country code if possible.")
    professional_phone_input = st.text_input(
        "Professional mobile / WhatsApp number",
        value=selected[3] or "",
        placeholder="Example: 9876543210",
        key=f"professional_phone_{selected[0]}"
    )
    if st.button("Save professional number", key=f"save_phone_{selected[0]}"):
        cleaned_phone = re.sub(r"\D", "", professional_phone_input)
        if len(cleaned_phone) not in (10, 12):
            st.error("Enter a valid 10-digit Indian number or 12 digits including country code.")
        else:
            with get_db() as conn:
                conn.execute(
                    "UPDATE professionals SET phone = ? WHERE id = ?",
                    (cleaned_phone, selected[0])
                )
            st.success("Professional contact number saved for WhatsApp and SMS.")
            st.rerun()

    with get_db() as conn:
        bookings = conn.execute("""
            SELECT
                id, customer_name, customer_phone,
                service, address, booking_date,
                booking_time, problem, status
            FROM bookings
            WHERE professional_id = ?
            ORDER BY id DESC
        """, (selected[0],)).fetchall()

    if not bookings:
        st.info("No new bookings for this professional.")
        return

    for b in bookings:
        with st.expander(f"New job FX-{b[0]} – {b[3]}"):
            st.write("**Customer:**", b[1])
            st.write("**Phone:**", b[2])
            st.write("**Service:**", b[3])
            st.write("**Address:**", b[4])
            st.write("**Date:**", b[5])
            st.write("**Time:**", b[6])
            st.write("**Problem:**", b[7])
            st.write("**Status:**", b[8])

            booking_data = {
                "id": b[0],
                "customer_name": b[1],
                "customer_phone": b[2],
                "service": b[3],
                "address": b[4],
                "booking_date": b[5],
                "booking_time": b[6],
                "problem": b[7],
            }
            notify_url = make_whatsapp_url(
                selected[3],
                booking_whatsapp_message(booking_data)
            )
            if notify_url:
                st.link_button(
                    "Prepare WhatsApp message",
                    notify_url,
                    key=f"whatsapp_{b[0]}"
                )
            else:
                st.caption("Add this professional's mobile number to enable WhatsApp and SMS options.")

            sms_notify_url = make_sms_url(
                selected[3],
                booking_whatsapp_message(booking_data)
            )
            if sms_notify_url:
                st.link_button(
                    "Prepare SMS message",
                    sms_notify_url,
                    key=f"sms_{b[0]}"
                )

            new_status = st.selectbox(
                "Update booking status",
                ["New", "Accepted", "On the way", "Completed", "Rejected"],
                index=["New", "Accepted", "On the way",
                       "Completed", "Rejected"].index(b[8]),
                key=f"status_{b[0]}"
            )

            if st.button("Save status", key=f"save_{b[0]}"):
                with get_db() as conn:
                    conn.execute("""
                        UPDATE bookings SET status = ?
                        WHERE id = ?
                    """, (new_status, b[0]))
                st.success("Booking status updated.")
                st.rerun()

# ---------------- MAIN APP ----------------

if not st.session_state.logged_in:
    login_page()

else:
    with st.sidebar:
        st.markdown("## FIXORA 🔧")
        st.write("Welcome, " + st.session_state.customer_name)

        page = st.radio(
            "Navigation",
            ["Home", "My bookings", "Professional inbox"],
            index=["Home", "My bookings", "Professional inbox"].index(
                st.session_state.page
                if st.session_state.page in
                ["Home", "My bookings", "Professional inbox"]
                else "Home"
            )
        )

        if st.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.selected_service = ""
            st.session_state.page = "Home"
            st.rerun()

    if st.session_state.page == "Service details":
        service_page()
    elif st.session_state.page == "Booking success":
        success_page()
    elif page == "My bookings":
        my_bookings()
    elif page == "Professional inbox":
        professional_inbox()
    else:
        st.session_state.page = "Home"
        home_page()

st.markdown("""
<div class="footer">
    FIXORA © 2026 · YOUR HOME. OUR EXPERTISE.
</div>
""", unsafe_allow_html=True)
