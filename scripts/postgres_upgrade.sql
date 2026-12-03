-- ============================================================================
-- ServiceConnect PostgreSQL 18 Non-Destructive Schema & Category Upgrade
-- Port: 5433 | Database: serviceconnect
-- Safe to run on an existing database: preserves all tables & existing rows.
-- ============================================================================

-- 1. Extend providers table
ALTER TABLE providers
    ADD COLUMN IF NOT EXISTS category_details JSONB DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS portfolio_images JSONB DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS offers_multi_day BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS offers_outstation BOOLEAN NOT NULL DEFAULT FALSE;

-- 2. Extend service_requests table
ALTER TABLE service_requests
    ADD COLUMN IF NOT EXISTS subcategory VARCHAR(150),
    ADD COLUMN IF NOT EXISTS start_date DATE,
    ADD COLUMN IF NOT EXISTS end_date DATE,
    ADD COLUMN IF NOT EXISTS total_days INTEGER NOT NULL DEFAULT 1,
    ADD COLUMN IF NOT EXISTS request_details JSONB DEFAULT '{}'::jsonb;

UPDATE service_requests
SET start_date = preferred_date, end_date = preferred_date
WHERE start_date IS NULL;

-- 3. Extend bookings table
ALTER TABLE bookings
    ADD COLUMN IF NOT EXISTS subcategory VARCHAR(150),
    ADD COLUMN IF NOT EXISTS start_date DATE,
    ADD COLUMN IF NOT EXISTS end_date DATE,
    ADD COLUMN IF NOT EXISTS total_days INTEGER NOT NULL DEFAULT 1,
    ADD COLUMN IF NOT EXISTS booking_details JSONB DEFAULT '{}'::jsonb;

UPDATE bookings
SET start_date = booking_date, end_date = booking_date
WHERE start_date IS NULL;

-- 4. Ensure unique (category, service_name) constraint on services
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'uq_service_category_name'
    ) THEN
        ALTER TABLE services ADD CONSTRAINT uq_service_category_name UNIQUE (category, service_name);
    END IF;
END $$;

-- 5. Insert all new & expanded service categories and subcategories
INSERT INTO services (category, service_name, description, base_price) VALUES
-- 1. Salon Services
('Salon Services', 'Haircut', 'Professional haircut and styling consultation', 300),
('Salon Services', 'Hairstyling', 'Blow-dry, curls, straightening, and occasion hairstyling', 500),
('Salon Services', 'Hair Spa', 'Deep conditioning and nourishing scalp hair spa treatment', 800),
('Salon Services', 'Hair Colouring', 'Root touch-up, global colour, or highlights', 1500),
('Salon Services', 'Facial', 'Skin-type specific cleansing, exfoliation, and glow facial', 900),
('Salon Services', 'Waxing', 'Hygienic full-arm, leg, or full-body waxing service', 600),
('Salon Services', 'Threading', 'Precision eyebrow and upper-lip threading', 100),
('Salon Services', 'Manicure', 'Hand grooming, cuticle care, scrub, and polish', 450),
('Salon Services', 'Pedicure', 'Foot soak, exfoliation, nail shaping, and massage', 550),
('Salon Services', 'Bridal Beauty Services', 'Pre-bridal and bridal beauty grooming packages', 4500),
('Salon Services', 'Home Salon Services', 'Convenient salon grooming at your doorstep', 700),

-- 2. Spa Services
('Spa Services', 'Full Body Massage', 'Relaxing full-body Swedish or Ayurvedic oil massage', 1500),
('Spa Services', 'Head Massage', 'Stress-relieving warm oil champi and scalp therapy', 400),
('Spa Services', 'Foot Massage', 'Reflexology and tired-foot acupressure massage', 500),
('Spa Services', 'Relaxation Therapy', 'Aromatherapy and deep tissue stress-relief session', 1800),
('Spa Services', 'Body Spa', 'Full body scrub, wrap, and rejuvenation therapy', 2200),
('Spa Services', 'Home Spa Services', 'Complete spa setup and massage therapy at home', 1800),

-- 3. Cleaning Services (Expanded; existing records preserved)
('Cleaning Services', 'Full Home Cleaning', 'Complete dusting, mopping, and sanitization of entire residence', 1800),
('Cleaning Services', 'Kitchen Deep Cleaning', 'Grease removal from chimney, cabinets, stove, and sink', 900),
('Cleaning Services', 'Bathroom Deep Cleaning', 'Tile descaling, fixture polishing, and disinfection', 600),
('Cleaning Services', 'Bedroom Cleaning', 'Wardrobe exterior, bed frame, fan, and floor deep cleaning', 500),
('Cleaning Services', 'Living Room Cleaning', 'Upholstery vacuuming, furniture dusting, and floor polish', 600),
('Cleaning Services', 'Sofa Cleaning', 'Foam scrubbing and wet vacuum extraction for sofas', 750),
('Cleaning Services', 'Carpet Cleaning', 'Deep stain removal and shampooing for rugs and carpets', 700),
('Cleaning Services', 'Window Cleaning', 'Interior and exterior glass, grills, and channel tracks', 500),
('Cleaning Services', 'Move-in / Move-out Cleaning', 'Empty house intensive sanitization before or after shifting', 2500),
('Cleaning Services', 'Complete House Deep Cleaning', 'Top-to-bottom machine scrubbing and sanitization', 3000),

-- 4. Cooking Services
('Cooking Services', 'Daily Home Cook', 'Hygienic home-style breakfast, lunch, or dinner preparation', 3500),
('Cooking Services', 'Wedding Cook', 'Traditional multi-day wedding feast and catering cook', 5000),
('Cooking Services', 'Function Cook', 'Experienced cook for havan, anniversary, and family functions', 3000),
('Cooking Services', 'Private Chef', 'Curated multi-course dining experience at your residence', 3500),
('Cooking Services', 'Birthday Party Cook', 'Party snacks, starters, and main course preparation', 2500),
('Cooking Services', 'Festival Cooking', 'Special festive sweets, thalis, and traditional dishes', 2500),
('Cooking Services', 'Catering Assistance', 'Skilled kitchen helpers and sous-chefs for large gatherings', 1500),

-- 5. Home Tutor Services
('Home Tutor Services', 'Primary School Tutor', 'All-subjects foundation coaching for Classes 1 to 5', 2500),
('Home Tutor Services', 'Secondary School Tutor', 'Comprehensive CBSE/ICSE/JKBOSE tutoring for Classes 6 to 10', 3500),
('Home Tutor Services', 'Mathematics Tutor', 'Dedicated Algebra, Geometry, Trigonometry, and Calculus coaching', 3000),
('Home Tutor Services', 'Science Tutor', 'Physics, Chemistry, and Biology concept clarity & exam prep', 3000),
('Home Tutor Services', 'English Tutor', 'Grammar, literature, spoken English, and writing skills', 2500),
('Home Tutor Services', 'Computer Science Tutor', 'School CS, Python, SQL, and fundamentals coaching', 3500),
('Home Tutor Services', 'Coding Tutor', 'Programming, web development, DSA, and logic building', 4000),
('Home Tutor Services', 'Competitive Exam Tutor', 'JEE, NEET, CUET, and scholarship test preparation', 4500),
('Home Tutor Services', 'Online Tutor', 'Interactive live 1-on-1 online tuition sessions', 2500),
('Home Tutor Services', 'Home Tuition', 'Personalized face-to-face tutoring at your home', 3500),

-- 6. Makeup Artist Services
('Makeup Artist Services', 'Bridal Makeup', 'Complete bridal look with lashes, hairstyling, and dupatta setting', 12000),
('Makeup Artist Services', 'Engagement Makeup', 'Soft-glam or HD engagement makeup and hair styling', 6500),
('Makeup Artist Services', 'Reception Makeup', 'Evening reception glamour makeup with long-wear finish', 8000),
('Makeup Artist Services', 'Party Makeup', 'Fresh party-ready makeup and styling for family & friends', 2500),
('Makeup Artist Services', 'Wedding Guest Makeup', 'Group or individual sangeet and wedding guest makeup', 2200),
('Makeup Artist Services', 'HD Makeup', 'High-definition camera-ready base makeup', 5500),
('Makeup Artist Services', 'Airbrush Makeup', 'Waterproof sweat-resistant airbrush bridal/party finish', 9500),
('Makeup Artist Services', 'Hairstyling', 'Floral bun, soft waves, braids, and bridal hair accessories', 1500),
('Makeup Artist Services', 'Draping Services', 'Saree, lehenga dupatta, and traditional outfit draping', 800),

-- 7. Mehndi Artist Services
('Mehndi Artist Services', 'Bridal Mehndi', 'Intricate full-arm and leg bridal storytelling mehndi', 4500),
('Mehndi Artist Services', 'Arabic Mehndi', 'Flowing floral vines and bold shaded Arabic patterns', 1200),
('Mehndi Artist Services', 'Traditional Mehndi', 'Classic Indian paisley, mandala, and peacock designs', 1800),
('Mehndi Artist Services', 'Rajasthani Mehndi', 'Detailed Rajasthani dulha-dulhan and jaali artwork', 3500),
('Mehndi Artist Services', 'Engagement Mehndi', 'Elegant ring-ceremony full palm and wrist henna', 1800),
('Mehndi Artist Services', 'Party Mehndi', 'Quick stylish mehndi per hand for festive occasions', 500),
('Mehndi Artist Services', 'Simple Hand Mehndi', 'Minimalist modern bail or mandala hand design', 400),
('Mehndi Artist Services', 'Feet Mehndi', 'Bridal or festive ankle-to-toe henna artwork', 1000),

-- 8. Nail Artist Services
('Nail Artist Services', 'Nail Extensions', 'Durable soft-gel or tip nail extensions with shaping', 1500),
('Nail Artist Services', 'Gel Nails', 'Long-lasting UV-cured gel polish and glossy finish', 800),
('Nail Artist Services', 'Acrylic Nails', 'Sculpted high-strength acrylic nail enhancements', 1800),
('Nail Artist Services', 'Nail Art', 'Custom glitter, chrome, marble, and hand-painted nail art', 1000),
('Nail Artist Services', 'French Nails', 'Classic pink-and-white or modern coloured French tips', 950),
('Nail Artist Services', 'Bridal Nail Art', 'Custom bridal chrome, 3D stones, and pearl nail designs', 2500),
('Nail Artist Services', 'Nail Refilling', 'Infill maintenance for grown-out gel or acrylic sets', 900),
('Nail Artist Services', 'Nail Removal', 'Safe soak-off nail extension removal and cuticle oil care', 450),
('Nail Artist Services', 'Manicure', 'Cuticle grooming, exfoliation, massage, and nail care', 500),

-- 9. Driver Services
('Driver Services', 'Personal Driver', 'Reliable uniformed driver for daily personal or office commute', 800),
('Driver Services', 'Outstation Trip Driver', 'Experienced highway & hill-driving specialist for outstation tours', 1400),
('Driver Services', 'Wedding Function Driver', 'Dedicated chauffeur for wedding guests, baraat, and venue shuttles', 1200),
('Driver Services', 'Family Trip Driver', 'Polite family tour driver for multi-day temple or hill trips', 1300),
('Driver Services', 'Local City Driver', 'Hourly or half-day city errands and market chauffeur', 600),
('Driver Services', 'Full-Day Driver', '12-hour full-day personal chauffeur service within city', 950),
('Driver Services', 'Multi-Day Driver', 'Consecutive multi-day booked chauffeur for extended travel', 1300)
ON CONFLICT (category, service_name) DO NOTHING;
