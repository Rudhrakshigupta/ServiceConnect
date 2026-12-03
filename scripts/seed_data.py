import sys
import os
from pathlib import Path
from datetime import datetime, date, timedelta

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from backend.database import SessionLocal, engine, Base
from backend.migrations import ensure_schema_updates
from backend.models import User, Provider, Service, ProviderService, ServiceRequest, Booking, Review
from backend.auth import get_password_hash

DEMO_PASSWORD = "Demo@1234"

# Master Service Catalog (Broad categories and their specific task services)
MASTER_SERVICES = [
    # Electrician
    ("Electrician", "Wiring & Complete Rewiring", "Full residential and commercial electrical wiring and safety inspection", 800.0),
    ("Electrician", "Switchboard & Socket Repair", "Repairing faulty modular switchboards, MCBs, and socket fixtures", 250.0),
    ("Electrician", "Ceiling Fan & Exhaust Installation", "Mounting, balancing, and wiring of ceiling fans and exhaust units", 300.0),
    ("Electrician", "Inverter & UPS Setup", "Installation, battery connection, and load balancing for home inverters", 600.0),
    ("Electrician", "Short Circuit & Fault Finding", "Diagnosing electrical leakage, tripping breakers, and damaged lines", 500.0),

    # Plumber
    ("Plumber", "Pipe Leakage & Burst Repair", "Fixing concealed pipe leaks, PVC joints, and water pressure lines", 400.0),
    ("Plumber", "Tap & Shower Fixture Installation", "Installing mixer taps, showers, jet sprays, and bib cocks", 250.0),
    ("Plumber", "Water Tank Cleaning & Plumbing", "Overhead tank sanitization and float valve maintenance", 750.0),
    ("Plumber", "Drainage & Blockage Clearing", "Clearing choked sink, kitchen drain, or bathroom waste lines", 350.0),
    ("Plumber", "Geyser Water Line Connection", "Inlet/outlet pipeline fittings with pressure release valves", 450.0),

    # AC Technician
    ("AC Technician", "Split / Window AC Servicing", "Chemical foam jet cleaning of cooling coils and air filters", 500.0),
    ("AC Technician", "AC Gas Refill & Leak Testing", "Nitrogen pressure testing and R32 / R410A refrigerant charging", 1800.0),
    ("AC Technician", "AC Installation & Uninstallation", "Complete indoor and outdoor unit mounting with copper piping", 1200.0),
    ("AC Technician", "PCB Repair & Troubleshooting", "Motherboard electronic component repair and error code fix", 900.0),
    ("AC Technician", "Compressor Replacement", "Heavy duty compressor unbrazing, installation, and vacuuming", 2500.0),

    # Carpenter
    ("Carpenter", "Furniture Assembly & Repair", "Bed, wardrobe, bookshelf, and modular furniture setup", 450.0),
    ("Carpenter", "Door Lock & Handle Fitting", "Installing mortise locks, cylinder locks, and hydraulic hinges", 300.0),
    ("Carpenter", "Custom Modular Kitchen Fitting", "Cabinet alignment, hydraulic shutters, and trolley repair", 1500.0),
    ("Carpenter", "Wooden Partition & Paneling", "Decorative wall panelling, wooden partition, and acoustic boards", 2000.0),

    # Painter
    ("Painter", "Interior Wall Painting", "Emulsion, primer, putty coat, and 2-layer finish painting", 1500.0),
    ("Painter", "Exterior Weatherproof Coating", "Apex weatherproof exterior painting and anti-fungal treatment", 3000.0),
    ("Painter", "Waterproofing & Seepage Fix", "Dr. Fixit damp-proof chemical coating for damp walls and roofs", 1200.0),
    ("Painter", "Wood Polish & Enamel Paint", "Melamine, PU polish for wooden doors and enamel coat on grills", 900.0),

    # Computer Technician
    ("Computer Technician", "Laptop & PC OS Installation", "Genuine Windows/Linux installation, driver setup, and data backup", 500.0),
    ("Computer Technician", "Hardware Upgrades (SSD & RAM)", "SSD installation, cloning, and RAM expansion for slow laptops", 400.0),
    ("Computer Technician", "Laptop Screen & Keyboard Replacement", "Replacing damaged displays and faulty keyboard assemblies", 700.0),
    ("Computer Technician", "Home / Office Wi-Fi Networking", "Router setup, range extender installation, and LAN cabling", 600.0),
    ("Computer Technician", "Data Recovery & Virus Removal", "Malware cleanup, ransomware remediation, and disk recovery", 800.0),

    # Cleaning Services
    ("Cleaning Services", "Deep Home Cleaning (3BHK/Villa)", "Intensive cleaning of floors, windows, balconies, and fixtures", 2200.0),
    ("Cleaning Services", "Kitchen Deep Sanitization", "Degreasing chimneys, slabs, cabinets, and tiles", 900.0),
    ("Cleaning Services", "Bathroom & Tile Descaling", "Removing hard water stains and deep scrubbing sanitary ware", 600.0),
    ("Cleaning Services", "Sofa & Carpet Shampooing", "Fabric wet extraction shampoo cleaning with deodorizer", 800.0),

    # Appliance Repair
    ("Appliance Repair", "Washing Machine Repair", "Fixing spin motor, drainage pump, PCB, and drum bearings", 500.0),
    ("Appliance Repair", "Refrigerator Gas & Cooling Fix", "Thermostat check, relay replacement, and coil gas charging", 650.0),
    ("Appliance Repair", "Microwave & Induction Repair", "Magnetron, HV capacitor, touch panel, and coil replacement", 450.0),
    ("Appliance Repair", "Water Purifier (RO) Filter Change", "Membrane replacement, sediment filter, and TDS adjustment", 800.0),

    # Home Repair
    ("Home Repair", "Tile & Masonry Patchwork", "Replacing broken floor/wall tiles, grouting, and cement repair", 600.0),
    ("Home Repair", "Roof Leakage & Gutter Repair", "Rainwater gutter clearing, tin shed waterproofing", 800.0),
    ("Home Repair", "Curtain Rod & Mirror Mounting", "Drilling, anchor installation, and heavy wall hangings", 200.0),
    ("Home Repair", "General Handyman Hourly Service", "Multi-skilled handyman assistance for general home maintenance", 400.0),

    # ================= NEW CATEGORIES & SUBCATEGORIES =================
    # 1. Salon Services
    ("Salon Services", "Haircut", "Professional haircut and styling consultation", 300.0),
    ("Salon Services", "Hairstyling", "Blow-dry, curls, straightening, and occasion hairstyling", 500.0),
    ("Salon Services", "Hair Spa", "Deep conditioning and nourishing scalp hair spa treatment", 800.0),
    ("Salon Services", "Hair Colouring", "Root touch-up, global colour, or highlights", 1500.0),
    ("Salon Services", "Facial", "Skin-type specific cleansing, exfoliation, and glow facial", 900.0),
    ("Salon Services", "Waxing", "Hygienic full-arm, leg, or full-body waxing service", 600.0),
    ("Salon Services", "Threading", "Precision eyebrow and upper-lip threading", 100.0),
    ("Salon Services", "Manicure", "Hand grooming, cuticle care, scrub, and polish", 450.0),
    ("Salon Services", "Pedicure", "Foot soak, exfoliation, nail shaping, and massage", 550.0),
    ("Salon Services", "Bridal Beauty Services", "Pre-bridal and bridal beauty grooming packages", 4500.0),
    ("Salon Services", "Home Salon Services", "Convenient salon grooming at your doorstep", 700.0),

    # 2. Spa Services
    ("Spa Services", "Full Body Massage", "Relaxing full-body Swedish or Ayurvedic oil massage", 1500.0),
    ("Spa Services", "Head Massage", "Stress-relieving warm oil champi and scalp therapy", 400.0),
    ("Spa Services", "Foot Massage", "Reflexology and tired-foot acupressure massage", 500.0),
    ("Spa Services", "Relaxation Therapy", "Aromatherapy and deep tissue stress-relief session", 1800.0),
    ("Spa Services", "Body Spa", "Full body scrub, wrap, and rejuvenation therapy", 2200.0),
    ("Spa Services", "Home Spa Services", "Complete spa setup and massage therapy at home", 1800.0),

    # 3. Cleaning Services (Expanded Subcategories)
    ("Cleaning Services", "Full Home Cleaning", "Complete dusting, mopping, and sanitization of entire residence", 1800.0),
    ("Cleaning Services", "Kitchen Deep Cleaning", "Grease removal from chimney, cabinets, stove, and sink", 900.0),
    ("Cleaning Services", "Bathroom Deep Cleaning", "Tile descaling, fixture polishing, and disinfection", 600.0),
    ("Cleaning Services", "Bedroom Cleaning", "Wardrobe exterior, bed frame, fan, and floor deep cleaning", 500.0),
    ("Cleaning Services", "Living Room Cleaning", "Upholstery vacuuming, furniture dusting, and floor polish", 600.0),
    ("Cleaning Services", "Sofa Cleaning", "Foam scrubbing and wet vacuum extraction for sofas", 750.0),
    ("Cleaning Services", "Carpet Cleaning", "Deep stain removal and shampooing for rugs and carpets", 700.0),
    ("Cleaning Services", "Window Cleaning", "Interior and exterior glass, grills, and channel tracks", 500.0),
    ("Cleaning Services", "Move-in / Move-out Cleaning", "Empty house intensive sanitization before or after shifting", 2500.0),
    ("Cleaning Services", "Complete House Deep Cleaning", "Top-to-bottom machine scrubbing and sanitization", 3000.0),

    # 4. Cooking Services
    ("Cooking Services", "Daily Home Cook", "Hygienic home-style breakfast, lunch, or dinner preparation", 3500.0),
    ("Cooking Services", "Wedding Cook", "Traditional multi-day wedding feast and catering cook", 5000.0),
    ("Cooking Services", "Function Cook", "Experienced cook for havan, anniversary, and family functions", 3000.0),
    ("Cooking Services", "Private Chef", "Curated multi-course dining experience at your residence", 3500.0),
    ("Cooking Services", "Birthday Party Cook", "Party snacks, starters, and main course preparation", 2500.0),
    ("Cooking Services", "Festival Cooking", "Special festive sweets, thalis, and traditional dishes", 2500.0),
    ("Cooking Services", "Catering Assistance", "Skilled kitchen helpers and sous-chefs for large gatherings", 1500.0),

    # 5. Home Tutor Services
    ("Home Tutor Services", "Primary School Tutor", "All-subjects foundation coaching for Classes 1 to 5", 2500.0),
    ("Home Tutor Services", "Secondary School Tutor", "Comprehensive CBSE/ICSE/JKBOSE tutoring for Classes 6 to 10", 3500.0),
    ("Home Tutor Services", "Mathematics Tutor", "Dedicated Algebra, Geometry, Trigonometry, and Calculus coaching", 3000.0),
    ("Home Tutor Services", "Science Tutor", "Physics, Chemistry, and Biology concept clarity & exam prep", 3000.0),
    ("Home Tutor Services", "English Tutor", "Grammar, literature, spoken English, and writing skills", 2500.0),
    ("Home Tutor Services", "Computer Science Tutor", "School CS, Python, SQL, and fundamentals coaching", 3500.0),
    ("Home Tutor Services", "Coding Tutor", "Programming, web development, DSA, and logic building", 4000.0),
    ("Home Tutor Services", "Competitive Exam Tutor", "JEE, NEET, CUET, and scholarship test preparation", 4500.0),
    ("Home Tutor Services", "Online Tutor", "Interactive live 1-on-1 online tuition sessions", 2500.0),
    ("Home Tutor Services", "Home Tuition", "Personalized face-to-face tutoring at your home", 3500.0),

    # 6. Makeup Artist Services
    ("Makeup Artist Services", "Bridal Makeup", "Complete bridal look with lashes, hairstyling, and dupatta setting", 12000.0),
    ("Makeup Artist Services", "Engagement Makeup", "Soft-glam or HD engagement makeup and hair styling", 6500.0),
    ("Makeup Artist Services", "Reception Makeup", "Evening reception glamour makeup with long-wear finish", 8000.0),
    ("Makeup Artist Services", "Party Makeup", "Fresh party-ready makeup and styling for family & friends", 2500.0),
    ("Makeup Artist Services", "Wedding Guest Makeup", "Group or individual sangeet and wedding guest makeup", 2200.0),
    ("Makeup Artist Services", "HD Makeup", "High-definition camera-ready base makeup", 5500.0),
    ("Makeup Artist Services", "Airbrush Makeup", "Waterproof sweat-resistant airbrush bridal/party finish", 9500.0),
    ("Makeup Artist Services", "Hairstyling", "Floral bun, soft waves, braids, and bridal hair accessories", 1500.0),
    ("Makeup Artist Services", "Draping Services", "Saree, lehenga dupatta, and traditional outfit draping", 800.0),

    # 7. Mehndi Artist Services
    ("Mehndi Artist Services", "Bridal Mehndi", "Intricate full-arm and leg bridal storytelling mehndi", 4500.0),
    ("Mehndi Artist Services", "Arabic Mehndi", "Flowing floral vines and bold shaded Arabic patterns", 1200.0),
    ("Mehndi Artist Services", "Traditional Mehndi", "Classic Indian paisley, mandala, and peacock designs", 1800.0),
    ("Mehndi Artist Services", "Rajasthani Mehndi", "Detailed Rajasthani dulha-dulhan and jaali artwork", 3500.0),
    ("Mehndi Artist Services", "Engagement Mehndi", "Elegant ring-ceremony full palm and wrist henna", 1800.0),
    ("Mehndi Artist Services", "Party Mehndi", "Quick stylish mehndi per hand for festive occasions", 500.0),
    ("Mehndi Artist Services", "Simple Hand Mehndi", "Minimalist modern bail or mandala hand design", 400.0),
    ("Mehndi Artist Services", "Feet Mehndi", "Bridal or festive ankle-to-toe henna artwork", 1000.0),

    # 8. Nail Artist Services
    ("Nail Artist Services", "Nail Extensions", "Durable soft-gel or tip nail extensions with shaping", 1500.0),
    ("Nail Artist Services", "Gel Nails", "Long-lasting UV-cured gel polish and glossy finish", 800.0),
    ("Nail Artist Services", "Acrylic Nails", "Sculpted high-strength acrylic nail enhancements", 1800.0),
    ("Nail Artist Services", "Nail Art", "Custom glitter, chrome, marble, and hand-painted nail art", 1000.0),
    ("Nail Artist Services", "French Nails", "Classic pink-and-white or modern coloured French tips", 950.0),
    ("Nail Artist Services", "Bridal Nail Art", "Custom bridal chrome, 3D stones, and pearl nail designs", 2500.0),
    ("Nail Artist Services", "Nail Refilling", "Infill maintenance for grown-out gel or acrylic sets", 900.0),
    ("Nail Artist Services", "Nail Removal", "Safe soak-off nail extension removal and cuticle oil care", 450.0),
    ("Nail Artist Services", "Manicure", "Cuticle grooming, exfoliation, massage, and nail care", 500.0),

    # 9. Driver Services
    ("Driver Services", "Personal Driver", "Reliable uniformed driver for daily personal or office commute", 800.0),
    ("Driver Services", "Outstation Trip Driver", "Experienced highway & hill-driving specialist for outstation tours", 1400.0),
    ("Driver Services", "Wedding Function Driver", "Dedicated chauffeur for wedding guests, baraat, and venue shuttles", 1200.0),
    ("Driver Services", "Family Trip Driver", "Polite family tour driver for multi-day temple or hill trips", 1300.0),
    ("Driver Services", "Local City Driver", "Hourly or half-day city errands and market chauffeur", 600.0),
    ("Driver Services", "Full-Day Driver", "12-hour full-day personal chauffeur service within city", 950.0),
    ("Driver Services", "Multi-Day Driver", "Consecutive multi-day booked chauffeur for extended travel", 1300.0)
]

# 27 Providers (3 in each of 9 categories)
PROVIDERS_DATA = [
    # 1. Electricians
    {
        "name": "Sunil Sharma",
        "email": "sunil.electrician@example.com",
        "phone": "+91 94191 10001",
        "category": "Electrician",
        "description": "Licensed government certified master electrician with 12 years of hands-on experience in residential and commercial wiring.",
        "experience": 12,
        "radius": 15.0,
        "price": 300.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "services": [
            ("Wiring & Complete Rewiring", 850.0),
            ("Switchboard & Socket Repair", 250.0),
            ("Ceiling Fan & Exhaust Installation", 300.0),
            ("Inverter & UPS Setup", 600.0),
            ("Short Circuit & Fault Finding", 500.0)
        ]
    },
    {
        "name": "Manzoor Ahmed",
        "email": "manzoor.electrician@example.com",
        "phone": "+91 94191 10002",
        "category": "Electrician",
        "description": "Expert in inverter setups, home automation wiring, and emergency fault finding across Jammu South.",
        "experience": 7,
        "radius": 12.0,
        "price": 250.0,
        "location": "Trikuta Nagar, Jammu",
        "available": True,
        "services": [
            ("Switchboard & Socket Repair", 200.0),
            ("Ceiling Fan & Exhaust Installation", 280.0),
            ("Inverter & UPS Setup", 550.0)
        ]
    },
    {
        "name": "Vikas Chib",
        "email": "vikas.electrician@example.com",
        "phone": "+91 94191 10003",
        "category": "Electrician",
        "description": "Specialist in industrial wiring and modern apartment electrical installations.",
        "experience": 3,
        "radius": 10.0,
        "price": 200.0,
        "location": "Janipur, Jammu",
        "available": False,  # Unavailable to demonstrate filter
        "services": [
            ("Switchboard & Socket Repair", 220.0),
            ("Ceiling Fan & Exhaust Installation", 250.0)
        ]
    },

    # 2. Plumbers
    {
        "name": "Rakesh Jamwal",
        "email": "rakesh.plumber@example.com",
        "phone": "+91 94192 20001",
        "category": "Plumber",
        "description": "Experienced master plumber specializing in modern CP sanitary fittings, water tanks, and leak detection.",
        "experience": 10,
        "radius": 15.0,
        "price": 350.0,
        "location": "Channi Himmat, Jammu",
        "available": True,
        "services": [
            ("Pipe Leakage & Burst Repair", 400.0),
            ("Tap & Shower Fixture Installation", 250.0),
            ("Water Tank Cleaning & Plumbing", 750.0),
            ("Geyser Water Line Connection", 450.0)
        ]
    },
    {
        "name": "Surinder Singh",
        "email": "surinder.plumber@example.com",
        "phone": "+91 94192 20002",
        "category": "Plumber",
        "description": "Prompt plumbing solutions for drainage blockages, pipe fittings, and bathroom renovations.",
        "experience": 5,
        "radius": 12.0,
        "price": 300.0,
        "location": "Bakshi Nagar, Jammu",
        "available": True,
        "services": [
            ("Pipe Leakage & Burst Repair", 350.0),
            ("Tap & Shower Fixture Installation", 220.0),
            ("Drainage & Blockage Clearing", 300.0)
        ]
    },
    {
        "name": "Ashok Kumar",
        "email": "ashok.plumber@example.com",
        "phone": "+91 94192 20003",
        "category": "Plumber",
        "description": "Reliable domestic plumbing and sanitary maintenance throughout Jammu city.",
        "experience": 4,
        "radius": 8.0,
        "price": 250.0,
        "location": "Talab Tillo, Jammu",
        "available": True,
        "services": [
            ("Tap & Shower Fixture Installation", 200.0),
            ("Drainage & Blockage Clearing", 320.0)
        ]
    },

    # 3. AC Technicians
    {
        "name": "Mohit Gupta",
        "email": "mohit.ac@example.com",
        "phone": "+91 94193 30001",
        "category": "AC Technician",
        "description": "Certified HVAC professional for Daikin, Voltas, LG, and Blue Star AC systems. 9 years experience.",
        "experience": 9,
        "radius": 20.0,
        "price": 500.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "services": [
            ("Split / Window AC Servicing", 500.0),
            ("AC Gas Refill & Leak Testing", 1800.0),
            ("AC Installation & Uninstallation", 1200.0),
            ("PCB Repair & Troubleshooting", 950.0)
        ]
    },
    {
        "name": "Tariq Mir",
        "email": "tariq.ac@example.com",
        "phone": "+91 94193 30002",
        "category": "AC Technician",
        "description": "Fast cooling diagnostic expert, copper piping installation, and gas leakage rectification.",
        "experience": 6,
        "radius": 15.0,
        "price": 450.0,
        "location": "Shastri Nagar, Jammu",
        "available": True,
        "services": [
            ("Split / Window AC Servicing", 450.0),
            ("AC Gas Refill & Leak Testing", 1700.0),
            ("AC Installation & Uninstallation", 1100.0)
        ]
    },
    {
        "name": "Deepak Dogra",
        "email": "deepak.ac@example.com",
        "phone": "+91 94193 30003",
        "category": "AC Technician",
        "description": "Specialized in VRV/VRF multi-split systems and commercial chillers.",
        "experience": 2,
        "radius": 10.0,
        "price": 400.0,
        "location": "Roop Nagar, Jammu",
        "available": True,
        "services": [
            ("Split / Window AC Servicing", 400.0),
            ("AC Installation & Uninstallation", 1000.0)
        ]
    },

    # 4. Carpenters
    {
        "name": "Jagjeet Singh",
        "email": "jagjeet.carpenter@example.com",
        "phone": "+91 94194 40001",
        "category": "Carpenter",
        "description": "Master wood craftsman for customized wardrobes, modular kitchens, and high-finish furniture.",
        "experience": 14,
        "radius": 15.0,
        "price": 400.0,
        "location": "Satwari, Jammu",
        "available": True,
        "services": [
            ("Furniture Assembly & Repair", 450.0),
            ("Door Lock & Handle Fitting", 300.0),
            ("Custom Modular Kitchen Fitting", 1500.0),
            ("Wooden Partition & Paneling", 2200.0)
        ]
    },
    {
        "name": "Balwan Raj",
        "email": "balwan.carpenter@example.com",
        "phone": "+91 94194 40002",
        "category": "Carpenter",
        "description": "Furniture repair, bed alignment, door locks, and hinge replacements.",
        "experience": 8,
        "radius": 12.0,
        "price": 350.0,
        "location": "Janipur, Jammu",
        "available": True,
        "services": [
            ("Furniture Assembly & Repair", 400.0),
            ("Door Lock & Handle Fitting", 280.0)
        ]
    },
    {
        "name": "Pawan Verma",
        "email": "pawan.carpenter@example.com",
        "phone": "+91 94194 40003",
        "category": "Carpenter",
        "description": "Quick wooden repairs and new door/window installations.",
        "experience": 4,
        "radius": 10.0,
        "price": 300.0,
        "location": "Sainik Colony, Jammu",
        "available": False,  # Unavailable
        "services": [
            ("Furniture Assembly & Repair", 350.0),
            ("Door Lock & Handle Fitting", 250.0)
        ]
    },

    # 5. Painters
    {
        "name": "Kewal Krishan",
        "email": "kewal.painter@example.com",
        "phone": "+91 94195 50001",
        "category": "Painter",
        "description": "Premium Asian Paints & Berger certified contractor. Interior and exterior painting with warranty.",
        "experience": 15,
        "radius": 20.0,
        "price": 1000.0,
        "location": "Trikuta Nagar, Jammu",
        "available": True,
        "services": [
            ("Interior Wall Painting", 1500.0),
            ("Exterior Weatherproof Coating", 3000.0),
            ("Waterproofing & Seepage Fix", 1200.0),
            ("Wood Polish & Enamel Paint", 900.0)
        ]
    },
    {
        "name": "Naresh Kumar",
        "email": "naresh.painter@example.com",
        "phone": "+91 94195 50002",
        "category": "Painter",
        "description": "Damp wall waterproofing specialist and modern texture wall designs.",
        "experience": 7,
        "radius": 15.0,
        "price": 800.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "services": [
            ("Interior Wall Painting", 1400.0),
            ("Waterproofing & Seepage Fix", 1100.0)
        ]
    },
    {
        "name": "Subhash Saini",
        "email": "subhash.painter@example.com",
        "phone": "+91 94195 50003",
        "category": "Painter",
        "description": "Affordable residential painting and enamel touchups.",
        "experience": 3,
        "radius": 10.0,
        "price": 600.0,
        "location": "Narwal, Jammu",
        "available": True,
        "services": [
            ("Interior Wall Painting", 1200.0),
            ("Wood Polish & Enamel Paint", 800.0)
        ]
    },

    # 6. Computer Technicians
    {
        "name": "Arun Khajuria",
        "email": "arun.tech@example.com",
        "phone": "+91 94196 60001",
        "category": "Computer Technician",
        "description": "Hardware engineer and Microsoft certified professional. Chip-level laptop repair and networking.",
        "experience": 11,
        "radius": 15.0,
        "price": 400.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "services": [
            ("Laptop & PC OS Installation", 500.0),
            ("Hardware Upgrades (SSD & RAM)", 400.0),
            ("Laptop Screen & Keyboard Replacement", 700.0),
            ("Home / Office Wi-Fi Networking", 600.0),
            ("Data Recovery & Virus Removal", 800.0)
        ]
    },
    {
        "name": "Rohit Raina",
        "email": "rohit.tech@example.com",
        "phone": "+91 94196 60002",
        "category": "Computer Technician",
        "description": "Doorstep computer servicing, SSD upgrades, antivirus setup, and Wi-Fi range troubleshooting.",
        "experience": 5,
        "radius": 12.0,
        "price": 350.0,
        "location": "Janipur, Jammu",
        "available": True,
        "services": [
            ("Laptop & PC OS Installation", 450.0),
            ("Hardware Upgrades (SSD & RAM)", 350.0),
            ("Home / Office Wi-Fi Networking", 500.0)
        ]
    },
    {
        "name": "Sahil Bakshi",
        "email": "sahil.tech@example.com",
        "phone": "+91 94196 60003",
        "category": "Computer Technician",
        "description": "Custom gaming PC building, thermal pasting, and hardware benchmarks.",
        "experience": 3,
        "radius": 10.0,
        "price": 300.0,
        "location": "Bakshi Nagar, Jammu",
        "available": True,
        "services": [
            ("Laptop & PC OS Installation", 400.0),
            ("Hardware Upgrades (SSD & RAM)", 300.0)
        ]
    },

    # 7. Cleaning Services
    {
        "name": "Kuldeep Bali",
        "email": "kuldeep.clean@example.com",
        "phone": "+91 94197 70001",
        "category": "Cleaning Services",
        "description": "Owner of CleanCity Jammu. Industrial cleaning equipment, vacuuming, and hospital-grade sanitization.",
        "experience": 8,
        "radius": 20.0,
        "price": 800.0,
        "location": "Channi Himmat, Jammu",
        "available": True,
        "services": [
            ("Deep Home Cleaning (3BHK/Villa)", 2200.0),
            ("Kitchen Deep Sanitization", 900.0),
            ("Bathroom & Tile Descaling", 600.0),
            ("Sofa & Carpet Shampooing", 800.0)
        ]
    },
    {
        "name": "Anita Devi",
        "email": "anita.clean@example.com",
        "phone": "+91 94197 70002",
        "category": "Cleaning Services",
        "description": "Specialized team for kitchen degreasing, bathroom descaling, and pre-festival deep cleaning.",
        "experience": 6,
        "radius": 15.0,
        "price": 600.0,
        "location": "Trikuta Nagar, Jammu",
        "available": True,
        "services": [
            ("Kitchen Deep Sanitization", 850.0),
            ("Bathroom & Tile Descaling", 550.0),
            ("Sofa & Carpet Shampooing", 750.0)
        ]
    },
    {
        "name": "Rajesh Mehra",
        "email": "rajesh.clean@example.com",
        "phone": "+91 94197 70003",
        "category": "Cleaning Services",
        "description": "Commercial office and showroom floor buffing and high-pressure washing.",
        "experience": 3,
        "radius": 12.0,
        "price": 500.0,
        "location": "Talab Tillo, Jammu",
        "available": True,
        "services": [
            ("Bathroom & Tile Descaling", 500.0),
            ("Sofa & Carpet Shampooing", 700.0)
        ]
    },

    # 8. Appliance Repair
    {
        "name": "Ajay Manhas",
        "email": "ajay.appliance@example.com",
        "phone": "+91 94198 80001",
        "category": "Appliance Repair",
        "description": "Authorized multi-brand technician for Samsung, IFB, Whirlpool, and Kent RO systems.",
        "experience": 13,
        "radius": 15.0,
        "price": 400.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "services": [
            ("Washing Machine Repair", 500.0),
            ("Refrigerator Gas & Cooling Fix", 650.0),
            ("Microwave & Induction Repair", 450.0),
            ("Water Purifier (RO) Filter Change", 800.0)
        ]
    },
    {
        "name": "Mukesh Bhat",
        "email": "mukesh.appliance@example.com",
        "phone": "+91 94198 80002",
        "category": "Appliance Repair",
        "description": "Top load & front load washing machine electronic PCB and drum specialist.",
        "experience": 7,
        "radius": 12.0,
        "price": 350.0,
        "location": "Janipur, Jammu",
        "available": True,
        "services": [
            ("Washing Machine Repair", 450.0),
            ("Refrigerator Gas & Cooling Fix", 600.0)
        ]
    },
    {
        "name": "Harish Sharma",
        "email": "harish.appliance@example.com",
        "phone": "+91 94198 80003",
        "category": "Appliance Repair",
        "description": "Water purifier RO membrane replacement and domestic microwave repair.",
        "experience": 2,
        "radius": 10.0,
        "price": 300.0,
        "location": "Roop Nagar, Jammu",
        "available": False,  # Unavailable
        "services": [
            ("Water Purifier (RO) Filter Change", 750.0),
            ("Microwave & Induction Repair", 400.0)
        ]
    },

    # 9. Home Repair
    {
        "name": "Gopal Dass",
        "email": "gopal.repair@example.com",
        "phone": "+91 94199 90001",
        "category": "Home Repair",
        "description": "All-round skilled handyman for masonry, tile repairs, curtain rod installations, and roof leakage fixes.",
        "experience": 12,
        "radius": 15.0,
        "price": 300.0,
        "location": "Shastri Nagar, Jammu",
        "available": True,
        "services": [
            ("Tile & Masonry Patchwork", 600.0),
            ("Roof Leakage & Gutter Repair", 800.0),
            ("Curtain Rod & Mirror Mounting", 200.0),
            ("General Handyman Hourly Service", 400.0)
        ]
    },
    {
        "name": "Sanjay Kapoor",
        "email": "sanjay.repair@example.com",
        "phone": "+91 94199 90002",
        "category": "Home Repair",
        "description": "Fast home maintenance, door fixing, wall mounting, and general civil repairs.",
        "experience": 6,
        "radius": 12.0,
        "price": 250.0,
        "location": "Bakshi Nagar, Jammu",
        "available": True,
        "services": [
            ("Curtain Rod & Mirror Mounting", 180.0),
            ("General Handyman Hourly Service", 350.0)
        ]
    },
    {
        "name": "Satish Thappa",
        "email": "satish.repair@example.com",
        "phone": "+91 94199 90003",
        "category": "Home Repair",
        "description": "Tile grouting, seepage plaster work, and household fittings.",
        "experience": 4,
        "radius": 10.0,
        "price": 200.0,
        "location": "Janipur, Jammu",
        "available": True,
        "services": [
            ("Tile & Masonry Patchwork", 550.0),
            ("Curtain Rod & Mirror Mounting", 150.0)
        ]
    },

    # 10. Salon Services
    {
        "name": "Simran Kaur",
        "email": "simran.salon@example.com",
        "phone": "+91 94190 11001",
        "category": "Salon Services",
        "description": "Certified hairstylist and beautician offering doorstep home salon, facials, hair spa, and bridal beauty services.",
        "experience": 8,
        "radius": 15.0,
        "price": 300.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "category_details": {"service_location": "Home & Salon", "specializations": "Hair Spa, Facial, Bridal Beauty"},
        "services": [
            ("Haircut", 300.0),
            ("Hairstyling", 500.0),
            ("Hair Spa", 800.0),
            ("Facial", 900.0),
            ("Waxing", 600.0),
            ("Threading", 100.0),
            ("Bridal Beauty Services", 4500.0),
            ("Home Salon Services", 700.0)
        ]
    },
    {
        "name": "Neha Mahajan",
        "email": "neha.salon@example.com",
        "phone": "+91 94190 11002",
        "category": "Salon Services",
        "description": "Modern hair colouring, keratin spa, manicure, pedicure, and home salon specialist.",
        "experience": 5,
        "radius": 12.0,
        "price": 250.0,
        "location": "Trikuta Nagar, Jammu",
        "available": True,
        "category_details": {"service_location": "Home & Salon", "specializations": "Hair Colouring, Manicure, Pedicure"},
        "services": [
            ("Haircut", 280.0),
            ("Hair Colouring", 1400.0),
            ("Manicure", 450.0),
            ("Pedicure", 550.0),
            ("Home Salon Services", 650.0)
        ]
    },

    # 11. Spa Services
    {
        "name": "Aarti Sharma",
        "email": "aarti.spa@example.com",
        "phone": "+91 94190 12001",
        "category": "Spa Services",
        "description": "Trained Ayurvedic & aromatherapy wellness therapist providing relaxation therapy and home spa services.",
        "experience": 7,
        "radius": 15.0,
        "price": 500.0,
        "location": "Channi Himmat, Jammu",
        "available": True,
        "category_details": {"therapy_styles": "Swedish, Ayurvedic, Aromatherapy", "home_visit": "Yes"},
        "services": [
            ("Full Body Massage", 1500.0),
            ("Head Massage", 400.0),
            ("Foot Massage", 500.0),
            ("Relaxation Therapy", 1800.0),
            ("Body Spa", 2200.0),
            ("Home Spa Services", 1800.0)
        ]
    },
    {
        "name": "Ritu Bhasin",
        "email": "ritu.spa@example.com",
        "phone": "+91 94190 12002",
        "category": "Spa Services",
        "description": "Reflexology, deep-tissue body spa, and stress-relief head massage specialist.",
        "experience": 4,
        "radius": 12.0,
        "price": 400.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "category_details": {"therapy_styles": "Reflexology, Deep Tissue", "home_visit": "Yes"},
        "services": [
            ("Head Massage", 380.0),
            ("Foot Massage", 480.0),
            ("Relaxation Therapy", 1650.0),
            ("Home Spa Services", 1700.0)
        ]
    },

    # 12. Cooking Services
    {
        "name": "Rameshwar Lal",
        "email": "rameshwar.cook@example.com",
        "phone": "+91 94190 13001",
        "category": "Cooking Services",
        "description": "Traditional Dogri, North Indian & Mughlai wedding and function cook available for multi-day family events.",
        "experience": 15,
        "radius": 25.0,
        "price": 2500.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "offers_multi_day": True,
        "category_details": {
            "cuisine_specialization": "Dogri Dham, North Indian, Punjabi, Sweets",
            "dietary_types": "Vegetarian & Non-Vegetarian",
            "event_experience": "150+ weddings and multi-day family functions"
        },
        "services": [
            ("Wedding Cook", 4800.0),
            ("Function Cook", 2800.0),
            ("Festival Cooking", 2400.0),
            ("Birthday Party Cook", 2400.0),
            ("Catering Assistance", 1500.0)
        ]
    },
    {
        "name": "Kavita Devi",
        "email": "kavita.cook@example.com",
        "phone": "+91 94190 13002",
        "category": "Cooking Services",
        "description": "Hygienic daily home cook and private chef specializing in satvik vegetarian and multi-day family meal prep.",
        "experience": 9,
        "radius": 15.0,
        "price": 1800.0,
        "location": "Trikuta Nagar, Jammu",
        "available": True,
        "offers_multi_day": True,
        "category_details": {
            "cuisine_specialization": "Home-style North Indian, Satvik Vegetarian, South Indian",
            "dietary_types": "Pure Vegetarian",
            "event_experience": "60+ havan, pooja, and multi-day family gatherings"
        },
        "services": [
            ("Daily Home Cook", 3200.0),
            ("Private Chef", 3200.0),
            ("Function Cook", 2500.0),
            ("Festival Cooking", 2200.0)
        ]
    },
    {
        "name": "Harpreet Singh",
        "email": "harpreet.cook@example.com",
        "phone": "+91 94190 13003",
        "category": "Cooking Services",
        "description": "Single-day birthday party and daily home meal cook (single-day bookings).",
        "experience": 4,
        "radius": 10.0,
        "price": 2000.0,
        "location": "Janipur, Jammu",
        "available": True,
        "offers_multi_day": False,
        "category_details": {
            "cuisine_specialization": "Punjabi, Chinese Starters, Snacks",
            "dietary_types": "Vegetarian & Non-Vegetarian",
            "event_experience": "Birthday parties & home dinners"
        },
        "services": [
            ("Daily Home Cook", 3000.0),
            ("Birthday Party Cook", 2200.0)
        ]
    },

    # 13. Home Tutor Services
    {
        "name": "Ananya Gupta",
        "email": "ananya.tutor@example.com",
        "phone": "+91 94190 14001",
        "category": "Home Tutor Services",
        "description": "M.Sc. Mathematics (Gold Medalist), B.Ed. Specializing in CBSE, ICSE, and JKBOSE Mathematics & Science.",
        "experience": 8,
        "radius": 12.0,
        "price": 2500.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "category_details": {
            "qualifications": "M.Sc. Mathematics, B.Ed.",
            "subjects": "Mathematics, Science, Physics",
            "classes_taught": "Classes 6 to 12",
            "teaching_modes": "Home Tuition, Online Tutor, Both"
        },
        "services": [
            ("Secondary School Tutor", 3200.0),
            ("Mathematics Tutor", 2800.0),
            ("Science Tutor", 2800.0),
            ("Competitive Exam Tutor", 4200.0),
            ("Home Tuition", 3200.0),
            ("Online Tutor", 2400.0)
        ]
    },
    {
        "name": "Raghavendra Koul",
        "email": "raghav.tutor@example.com",
        "phone": "+91 94190 14002",
        "category": "Home Tutor Services",
        "description": "B.Tech CSE software mentor teaching Python, Computer Science, Coding, and Primary/Secondary basics.",
        "experience": 5,
        "radius": 15.0,
        "price": 2200.0,
        "location": "Janipur, Jammu",
        "available": True,
        "category_details": {
            "qualifications": "B.Tech Computer Science",
            "subjects": "Computer Science, Coding, Python, English",
            "classes_taught": "Classes 1 to 12 & College",
            "teaching_modes": "Online Tutor, Home Tuition, Both"
        },
        "services": [
            ("Primary School Tutor", 2200.0),
            ("English Tutor", 2400.0),
            ("Computer Science Tutor", 3200.0),
            ("Coding Tutor", 3800.0),
            ("Online Tutor", 2200.0),
            ("Home Tuition", 3000.0)
        ]
    },

    # 14. Makeup Artist Services
    {
        "name": "Meenakshi Bakshi",
        "email": "meenakshi.makeup@example.com",
        "phone": "+91 94190 15001",
        "category": "Makeup Artist Services",
        "description": "Celebrity-trained bridal, HD, and airbrush makeup artist with 9 years of wedding & reception experience across Jammu.",
        "experience": 9,
        "radius": 25.0,
        "price": 2500.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "category_details": {
            "specialization": "Bridal, Airbrush & HD Makeup",
            "bridal_experience": "250+ Jammu & destination brides",
            "brands_used": "MAC, Huda Beauty, NARS, Dior"
        },
        "services": [
            ("Bridal Makeup", 11500.0),
            ("Engagement Makeup", 6000.0),
            ("Reception Makeup", 7500.0),
            ("HD Makeup", 5000.0),
            ("Airbrush Makeup", 9000.0),
            ("Hairstyling", 1400.0),
            ("Draping Services", 700.0)
        ]
    },
    {
        "name": "Sonia Kapoor",
        "email": "sonia.makeup@example.com",
        "phone": "+91 94190 15002",
        "category": "Makeup Artist Services",
        "description": "Party makeup, wedding guest glam, hairstyling, and saree draping specialist.",
        "experience": 4,
        "radius": 15.0,
        "price": 1500.0,
        "location": "Trikuta Nagar, Jammu",
        "available": True,
        "category_details": {
            "specialization": "Party & Wedding Guest Makeup",
            "bridal_experience": "Group party & sangeet styling specialist"
        },
        "services": [
            ("Party Makeup", 2200.0),
            ("Wedding Guest Makeup", 2000.0),
            ("Hairstyling", 1200.0),
            ("Draping Services", 650.0)
        ]
    },

    # 15. Mehndi Artist Services
    {
        "name": "Farah Naz",
        "email": "farah.mehndi@example.com",
        "phone": "+91 94190 16001",
        "category": "Mehndi Artist Services",
        "description": "Master bridal, Rajasthani, and Arabic mehndi designer using 100% organic chemical-free Sojat henna.",
        "experience": 10,
        "radius": 20.0,
        "price": 500.0,
        "location": "Channi Himmat, Jammu",
        "available": True,
        "category_details": {
            "mehndi_styles": "Bridal, Rajasthani, Arabic, Traditional",
            "bridal_experience": "300+ bridal & karwa chauth bookings"
        },
        "services": [
            ("Bridal Mehndi", 4200.0),
            ("Rajasthani Mehndi", 3400.0),
            ("Traditional Mehndi", 1700.0),
            ("Arabic Mehndi", 1100.0),
            ("Engagement Mehndi", 1600.0),
            ("Feet Mehndi", 950.0)
        ]
    },
    {
        "name": "Pooja Verma",
        "email": "pooja.mehndi@example.com",
        "phone": "+91 94190 16002",
        "category": "Mehndi Artist Services",
        "description": "Fast group party mehndi, minimalist simple hand designs, and Arabic trails.",
        "experience": 5,
        "radius": 15.0,
        "price": 400.0,
        "location": "Bakshi Nagar, Jammu",
        "available": True,
        "category_details": {
            "mehndi_styles": "Arabic, Party, Simple Hand",
            "bridal_experience": "Family & sangeet group events"
        },
        "services": [
            ("Arabic Mehndi", 1000.0),
            ("Party Mehndi", 450.0),
            ("Simple Hand Mehndi", 350.0),
            ("Engagement Mehndi", 1500.0)
        ]
    },

    # 16. Nail Artist Services
    {
        "name": "Tanya Sethi",
        "email": "tanya.nails@example.com",
        "phone": "+91 94190 17001",
        "category": "Nail Artist Services",
        "description": "Certified nail technician specializing in bridal nail art, soft-gel extensions, acrylics, and French tips.",
        "experience": 6,
        "radius": 15.0,
        "price": 500.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "category_details": {
            "nail_specializations": "Bridal 3D Nail Art, Acrylic & Soft-Gel Extensions, Chrome",
            "hygiene": "Hospital-grade UV tool sterilization"
        },
        "services": [
            ("Nail Extensions", 1400.0),
            ("Gel Nails", 750.0),
            ("Acrylic Nails", 1700.0),
            ("Nail Art", 950.0),
            ("French Nails", 900.0),
            ("Bridal Nail Art", 2400.0),
            ("Nail Refilling", 850.0),
            ("Nail Removal", 400.0),
            ("Manicure", 500.0)
        ]
    },
    {
        "name": "Kiran Dogra",
        "email": "kiran.nails@example.com",
        "phone": "+91 94190 17002",
        "category": "Nail Artist Services",
        "description": "Gel polish, nail refilling, removal, and classic manicure at home.",
        "experience": 3,
        "radius": 12.0,
        "price": 450.0,
        "location": "Trikuta Nagar, Jammu",
        "available": True,
        "category_details": {
            "nail_specializations": "Gel Polish, French Nails, Manicure"
        },
        "services": [
            ("Gel Nails", 700.0),
            ("French Nails", 850.0),
            ("Nail Refilling", 800.0),
            ("Nail Removal", 400.0),
            ("Manicure", 450.0)
        ]
    },

    # 17. Driver Services
    {
        "name": "Balbir Singh",
        "email": "balbir.driver@example.com",
        "phone": "+91 94190 18001",
        "category": "Driver Services",
        "description": "14 years safe driving experience across J&K, Himachal, Punjab, and Delhi. Specialist in outstation hill & multi-day trips.",
        "experience": 14,
        "radius": 50.0,
        "price": 800.0,
        "location": "Gandhi Nagar, Jammu",
        "available": True,
        "offers_multi_day": True,
        "offers_outstation": True,
        "category_details": {
            "vehicle_categories": "Hatchback, Sedan, SUV, Luxury Automatic",
            "availability_scope": "Local City & Outstation Multi-Day",
            "license_type": "Commercial & Private LMV Verified"
        },
        "services": [
            ("Personal Driver", 800.0),
            ("Outstation Trip Driver", 1400.0),
            ("Wedding Function Driver", 1200.0),
            ("Family Trip Driver", 1300.0),
            ("Full-Day Driver", 950.0),
            ("Multi-Day Driver", 1300.0)
        ]
    },
    {
        "name": "Kulwinder Raina",
        "email": "kulwinder.driver@example.com",
        "phone": "+91 94190 18002",
        "category": "Driver Services",
        "description": "Polite local city & full-day personal chauffeur for Jammu city errands, school drops, and weddings.",
        "experience": 6,
        "radius": 20.0,
        "price": 600.0,
        "location": "Bakshi Nagar, Jammu",
        "available": True,
        "offers_multi_day": False,
        "offers_outstation": False,
        "category_details": {
            "vehicle_categories": "Hatchback, Sedan, Compact SUV",
            "availability_scope": "Local Jammu City Only"
        },
        "services": [
            ("Local City Driver", 600.0),
            ("Personal Driver", 750.0),
            ("Full-Day Driver", 900.0),
            ("Wedding Function Driver", 1100.0)
        ]
    }
]

# 3 Verified Customer Accounts
CUSTOMERS_DATA = [
    {
        "name": "Rahul Verma",
        "email": "rahul.verma@example.com",
        "phone": "+91 98580 11111",
        "location": "Gandhi Nagar, Jammu"
    },
    {
        "name": "Priya Sharma",
        "email": "priya.sharma@example.com",
        "phone": "+91 98580 22222",
        "location": "Trikuta Nagar, Jammu"
    },
    {
        "name": "Amit Kumar",
        "email": "amit.kumar@example.com",
        "phone": "+91 98580 33333",
        "location": "Janipur, Jammu"
    }
]


def seed_database(reset: bool = False):
    print("Connecting to database...")
    db = SessionLocal()

    try:
        if reset:
            print("Resetting database tables...")
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            print("Tables recreated cleanly.")
        else:
            Base.metadata.create_all(bind=engine)
        ensure_schema_updates(engine)

        hashed_pwd = get_password_hash(DEMO_PASSWORD)

        # 1. Seed Master Catalog Services
        print("Seeding master service catalog...")
        service_map = {}
        for category, s_name, desc, base_p in MASTER_SERVICES:
            s_record = (
                db.query(Service)
                .filter(Service.category == category, Service.service_name == s_name)
                .first()
            )
            if not s_record:
                s_record = Service(
                    category=category,
                    service_name=s_name,
                    description=desc,
                    base_price=base_p
                )
                db.add(s_record)
                db.flush()
            service_map[(category, s_name)] = s_record
        db.commit()
        print(f"Master catalog verified ({len(service_map)} services).")

        # 2. Seed Customer Accounts
        print("Seeding customer accounts...")
        customer_users = []
        for c in CUSTOMERS_DATA:
            u = db.query(User).filter(User.email == c["email"]).first()
            if not u:
                u = User(
                    full_name=c["name"],
                    email=c["email"],
                    phone=c["phone"],
                    password_hash=hashed_pwd,
                    role="customer",
                    location=c["location"]
                )
                db.add(u)
                db.flush()
            customer_users.append(u)
        db.commit()
        print(f"Customer accounts ready ({len(customer_users)} accounts).")

        # 3. Seed Service Providers & Services
        print("Seeding service providers and their offered services...")
        provider_records = []
        for p_data in PROVIDERS_DATA:
            u = db.query(User).filter(User.email == p_data["email"]).first()
            if not u:
                u = User(
                    full_name=p_data["name"],
                    email=p_data["email"],
                    phone=p_data["phone"],
                    password_hash=hashed_pwd,
                    role="provider",
                    location=p_data["location"]
                )
                db.add(u)
                db.flush()

            prov = db.query(Provider).filter(Provider.user_id == u.id).first()
            if not prov:
                prov = Provider(
                    user_id=u.id,
                    category=p_data["category"],
                    description=p_data["description"],
                    experience_years=p_data["experience"],
                    service_radius_km=p_data["radius"],
                    starting_price=p_data["price"],
                    location=p_data["location"],
                    is_available=p_data["available"],
                    category_details=p_data.get("category_details", {}),
                    offers_multi_day=p_data.get("offers_multi_day", False),
                    offers_outstation=p_data.get("offers_outstation", False)
                )
                db.add(prov)
                db.flush()

            provider_records.append(prov)

            # Assign offered services
            for s_name, custom_p in p_data["services"]:
                s_key = (p_data["category"], s_name)
                service_obj = service_map.get(s_key)
                if service_obj:
                    existing_ps = (
                        db.query(ProviderService)
                        .filter(
                            ProviderService.provider_id == prov.id,
                            ProviderService.service_id == service_obj.id
                        )
                        .first()
                    )
                    if not existing_ps:
                        ps = ProviderService(
                            provider_id=prov.id,
                            service_id=service_obj.id,
                            custom_price=custom_p
                        )
                        db.add(ps)

        db.commit()
        print(f"Provider accounts and service offerings seeded ({len(provider_records)} providers).")

        # 4. Seed Realistic Sample Service Requests
        print("Seeding sample customer service requests...")
        sample_requests = [
            {
                "customer": customer_users[0],  # Rahul Verma
                "category": "Electrician",
                "desc": "Main switchboard tripping frequently in drawing room and two ceiling fans need balancing.",
                "location": "House No 42, Sector 2, Gandhi Nagar, Jammu",
                "date": date.today() + timedelta(days=1),
                "budget": 600.0,
                "status": "Booked"
            },
            {
                "customer": customer_users[1],  # Priya Sharma
                "category": "AC Technician",
                "desc": "Split AC not cooling properly in master bedroom, requires foam jet servicing and gas pressure check.",
                "location": "Lane 4, Near Shiva Temple, Trikuta Nagar, Jammu",
                "date": date.today() + timedelta(days=2),
                "budget": 1200.0,
                "status": "Completed"
            },
            {
                "customer": customer_users[2],  # Amit Kumar
                "category": "Plumber",
                "desc": "Concealed pipeline water leakage under bathroom washbasin causing floor seepage.",
                "location": "Near Main Market, Janipur, Jammu",
                "date": date.today() + timedelta(days=1),
                "budget": 500.0,
                "status": "Open"
            }
        ]

        created_requests = []
        for r_spec in sample_requests:
            req = (
                db.query(ServiceRequest)
                .filter(
                    ServiceRequest.customer_id == r_spec["customer"].id,
                    ServiceRequest.problem_description == r_spec["desc"]
                )
                .first()
            )
            if not req:
                req = ServiceRequest(
                    customer_id=r_spec["customer"].id,
                    service_category=r_spec["category"],
                    problem_description=r_spec["desc"],
                    location=r_spec["location"],
                    preferred_date=r_spec["date"],
                    budget=r_spec["budget"],
                    status=r_spec["status"]
                )
                db.add(req)
                db.flush()
            created_requests.append(req)
        db.commit()

        # 5. Seed Sample Bookings
        print("Seeding sample bookings...")
        # Booking 1: Rahul booked Sunil Sharma (Electrician) -> Accepted
        b1 = (
            db.query(Booking)
            .filter(
                Booking.service_request_id == created_requests[0].id,
                Booking.provider_id == provider_records[0].id
            )
            .first()
        )
        if not b1:
            b1 = Booking(
                service_request_id=created_requests[0].id,
                customer_id=customer_users[0].id,
                provider_id=provider_records[0].id,  # Sunil Sharma
                booking_date=date.today() + timedelta(days=1),
                agreed_price=550.0,
                status="Accepted",
                notes="Please bring replacement MCB if needed."
            )
            db.add(b1)

        # Booking 2: Priya booked Mohit Gupta (AC Technician) -> Completed
        # Find Mohit Gupta
        mohit_prov = next((p for p in provider_records if p.user.email == "mohit.ac@example.com"), provider_records[6])
        b2 = (
            db.query(Booking)
            .filter(
                Booking.service_request_id == created_requests[1].id,
                Booking.provider_id == mohit_prov.id
            )
            .first()
        )
        if not b2:
            b2 = Booking(
                service_request_id=created_requests[1].id,
                customer_id=customer_users[1].id,
                provider_id=mohit_prov.id,
                booking_date=date.today() - timedelta(days=2),
                agreed_price=1050.0,
                status="Completed",
                notes="Chemical cleaning and coil check completed successfully."
            )
            db.add(b2)
            db.flush()

            # 6. Seed Customer Review on Completed Booking
            rev = db.query(Review).filter(Review.booking_id == b2.id).first()
            if not rev:
                rev = Review(
                    booking_id=b2.id,
                    customer_id=customer_users[1].id,
                    provider_id=mohit_prov.id,
                    rating=5,
                    review_text="Excellent service! Mohit arrived right on time, explained the issue with the AC condenser coil, and fixed it within 45 minutes. Very professional and polite."
                )
                db.add(rev)

        # Additional Reviews on Sunil Sharma (Electrician) and Rakesh Jamwal (Plumber) for realistic ratings
        rakesh_prov = next((p for p in provider_records if p.user.email == "rakesh.plumber@example.com"), provider_records[3])

        # Booking 3: Completed booking for Sunil Sharma to showcase ratings
        req_extra_1 = (
            db.query(ServiceRequest)
            .filter(ServiceRequest.problem_description.like("%Ceiling fan wiring%"))
            .first()
        )
        if not req_extra_1:
            req_extra_1 = ServiceRequest(
                customer_id=customer_users[2].id,
                service_category="Electrician",
                problem_description="Ceiling fan wiring and bedroom inverter connection.",
                location="Sector 1, Trikuta Nagar, Jammu",
                preferred_date=date.today() - timedelta(days=5),
                budget=500.0,
                status="Completed"
            )
            db.add(req_extra_1)
            db.flush()

            b3 = Booking(
                service_request_id=req_extra_1.id,
                customer_id=customer_users[2].id,
                provider_id=provider_records[0].id,  # Sunil
                booking_date=date.today() - timedelta(days=5),
                agreed_price=500.0,
                status="Completed",
                notes="Inverter connected and tested."
            )
            db.add(b3)
            db.flush()

            rev3 = Review(
                booking_id=b3.id,
                customer_id=customer_users[2].id,
                provider_id=provider_records[0].id,
                rating=5,
                review_text="Sunil ji did a fantastic job with our inverter connection. Clean wiring and reasonable rates."
            )
            db.add(rev3)

        # Booking 4: Completed booking for Rakesh Jamwal (Plumber)
        req_extra_2 = (
            db.query(ServiceRequest)
            .filter(ServiceRequest.problem_description.like("%Bathroom pipe fitting%"))
            .first()
        )
        if not req_extra_2:
            req_extra_2 = ServiceRequest(
                customer_id=customer_users[0].id,
                service_category="Plumber",
                problem_description="Bathroom pipe fitting and shower mixer replacement.",
                location="Gandhi Nagar, Jammu",
                preferred_date=date.today() - timedelta(days=4),
                budget=450.0,
                status="Completed"
            )
            db.add(req_extra_2)
            db.flush()

            b4 = Booking(
                service_request_id=req_extra_2.id,
                customer_id=customer_users[0].id,
                provider_id=rakesh_prov.id,
                booking_date=date.today() - timedelta(days=4),
                agreed_price=450.0,
                status="Completed",
                notes="Shower mixer installed."
            )
            db.add(b4)
            db.flush()

            rev4 = Review(
                booking_id=b4.id,
                customer_id=customer_users[0].id,
                provider_id=rakesh_prov.id,
                rating=4,
                review_text="Good plumbing work done. Solved the leak cleanly without damaging any tiles."
            )
            db.add(rev4)

        db.commit()
        print("\n=======================================================")
        print(" ServiceConnect Database Successfully Seeded! ")
        print("=======================================================")
        print(f"Total Master Services: {len(MASTER_SERVICES)}")
        print(f"Total Providers:       {len(provider_records)} (3 per category)")
        print(f"Total Customers:       {len(customer_users)}")
        print(f"Demo Password:         {DEMO_PASSWORD}")
        print("\nDemo Customer Logins:")
        for c in CUSTOMERS_DATA:
            print(f" - {c['email']}  ({c['name']} - {c['location']})")
        print("\nDemo Provider Logins (Sample):")
        print(" - sunil.electrician@example.com (Electrician - Gandhi Nagar)")
        print(" - rakesh.plumber@example.com    (Plumber - Channi Himmat)")
        print(" - mohit.ac@example.com          (AC Technician - Gandhi Nagar)")
        print(" - arun.tech@example.com         (Computer Technician - Gandhi Nagar)")
        print(" - kuldeep.clean@example.com     (Cleaning - Channi Himmat)")
        print("=======================================================\n")

    except Exception as e:
        db.rollback()
        print(f"Error during database seeding: {e}")
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    reset_db = "--reset" in sys.argv
    seed_database(reset=reset_db)
