

USE SkincareDB;
START TRANSACTION;

-- 1. Skin types (5)
INSERT INTO SkinType (skin_type_id, type_name) VALUES
(1, 'Oily'),
(2, 'Dry'),
(3, 'Combination'),
(4, 'Sensitive'),
(5, 'Normal');

-- 2. Skin concerns (9)
INSERT INTO SkinConcern (concern_id, concern_name) VALUES
(1, 'Acne'),
(2, 'Dark Spots'),
(3, 'Redness'),
(4, 'Dehydration'),
(5, 'Fine Lines'),
(6, 'Excess Oil'),
(7, 'Uneven Texture'),
(8, 'Dryness'),
(9, 'Pores');

-- 3. Fictional brands (6)
INSERT INTO Brand (brand_id, name, country_of_origin) VALUES
(1, 'Luna Derm', 'France'),
(2, 'Bare Bloom', 'South Korea'),
(3, 'Pure Current', 'Germany'),
(4, 'Calm Lab', 'Japan'),
(5, 'Verdant Skin', 'Turkiye'),
(6, 'Cloud & Dew', 'United States');

-- 4. Ingredients (20)
INSERT INTO Ingredient (ingredient_id, name, function_type, potency_level, warning_note) VALUES
(1, 'Water', 'Solvent', 'Low', NULL),
(2, 'Glycerin', 'Humectant', 'Low', NULL),
(3, 'Niacinamide', 'Skin Conditioner', 'Medium', 'Individual sensitivity may vary.'),
(4, 'Hyaluronic Acid', 'Humectant', 'Low', NULL),
(5, 'Salicylic Acid', 'BHA Exfoliant', 'High', 'Potential irritation in combination with other exfoliants.'),
(6, 'Retinol', 'Retinoid', 'High', 'Potential irritation with other high-potency actives.'),
(7, 'Glycolic Acid', 'AHA Exfoliant', 'High', 'Potential irritation in combination with other exfoliants.'),
(8, 'Lactic Acid', 'AHA Exfoliant', 'Medium', 'Individual sensitivity may vary.'),
(9, 'Panthenol', 'Humectant', 'Low', NULL),
(10, 'Ceramide NP', 'Barrier Support', 'Low', NULL),
(11, 'Squalane', 'Emollient', 'Low', NULL),
(12, 'Azelaic Acid', 'Skin Conditioner', 'Medium', 'Individual sensitivity may vary.'),
(13, 'Ascorbic Acid', 'Antioxidant', 'High', 'Individual sensitivity may vary.'),
(14, 'Zinc PCA', 'Skin Conditioner', 'Medium', NULL),
(15, 'Allantoin', 'Soothing Agent', 'Low', NULL),
(16, 'Centella Asiatica Extract', 'Skin Conditioner', 'Low', NULL),
(17, 'Green Tea Extract', 'Antioxidant', 'Low', NULL),
(18, 'Urea', 'Humectant', 'Medium', 'Individual sensitivity may vary.'),
(19, 'Bisabolol', 'Skin Conditioner', 'Low', NULL),
(20, 'Tocopherol', 'Antioxidant', 'Low', NULL);

-- 5. Fictional users (5)
INSERT INTO AppUser (user_id, name, email, age, skin_type_id) VALUES
(1, 'Alex Morgan', 'alex@example.test', 23, 1),
(2, 'Jamie Taylor', 'jamie@example.test', 27, 2),
(3, 'Robin Ellis', 'robin@example.test', 31, 3),
(4, 'Casey Reed', 'casey@example.test', 24, 4),
(5, 'Jordan Lane', 'jordan@example.test', 29, 5);

-- 6. Fictional products (15); prices share one demo currency scale.
INSERT INTO Product (product_id, name, category, price, size_ml, description, brand_id) VALUES
(1, 'Luna Derm Gentle Cleanser', 'Cleanser', 8.50, 150, 'A lightweight daily facial cleanser.', 1),
(2, 'Bare Bloom Balancing Gel Cleanser', 'Cleanser', 15.90, 120, 'A refreshing gel cleanser.', 2),
(3, 'Cloud & Dew Hydrating Serum', 'Serum', 23.00, 30, 'A water-based hydration serum.', 6),
(4, 'Pure Current Barrier Cream', 'Moisturizer', 42.50, 50, 'A rich moisturizing cream.', 3),
(5, 'Verdant Skin Niacinamide Serum', 'Serum', 18.00, 30, 'A lightweight niacinamide serum.', 5),
(6, 'Luna Derm Vitamin C Serum', 'Serum', 49.90, 30, 'An antioxidant-focused serum.', 1),
(7, 'Pure Current Retinol Serum', 'Serum', 72.00, 30, 'A retinol-based serum.', 3),
(8, 'Bare Bloom Glycolic Toner', 'Toner', 21.75, 100, 'A glycolic acid exfoliating toner.', 2),
(9, 'Verdant Skin Salicylic Serum', 'Serum', 20.00, 30, 'A salicylic acid serum.', 5),
(10, 'Calm Lab Soothing Moisturizer', 'Moisturizer', 24.50, 50, 'A gentle-feeling daily moisturizer.', 4),
(11, 'Pure Current Azelaic Serum', 'Serum', 29.00, 30, 'An azelaic acid serum.', 3),
(12, 'Cloud & Dew Squalane Cream', 'Moisturizer', 28.00, 60, 'A creamy emollient moisturizer.', 6),
(13, 'Luna Derm Lactic Toner', 'Toner', 19.50, 100, 'A lactic acid exfoliating toner.', 1),
(14, 'Calm Lab Comfort Cream', 'Moisturizer', 31.00, 75, 'A rich cream containing urea and ceramide.', 4),
(15, 'Bare Bloom Green Tea Serum', 'Serum', 22.00, 40, 'A green tea antioxidant serum.', 2);

-- 7. Routines (5)
INSERT INTO Routine (routine_id, name, creation_date, user_id) VALUES
(1, 'Daily Balance', '2026-12-01', 1),
(2, 'Hydration Routine', '2026-12-01', 2),
(3, 'Active Ingredients Demo', '2026-12-02', 3),
(4, 'Gentle Routine', '2026-12-02', 4),
(5, 'Daily Antioxidant Routine', '2026-12-03', 5);

-- 8. Routine steps (25). Routine 3 intentionally contains a same-time conflict for testing.
INSERT INTO RoutineStep (step_id, time_of_day, step_order, routine_id, product_id) VALUES
(1, 'morning', 1, 1, 1),
(2, 'morning', 2, 1, 5),
(3, 'morning', 3, 1, 10),
(4, 'evening', 1, 1, 2),
(5, 'evening', 2, 1, 9),
(6, 'morning', 1, 2, 1),
(7, 'morning', 2, 2, 3),
(8, 'morning', 3, 2, 4),
(9, 'evening', 1, 2, 1),
(10, 'evening', 2, 2, 14),
(11, 'morning', 1, 3, 2),
(12, 'morning', 2, 3, 3),
(13, 'morning', 3, 3, 12),
(14, 'evening', 1, 3, 7),
(15, 'evening', 2, 3, 8),
(16, 'morning', 1, 4, 1),
(17, 'morning', 2, 4, 11),
(18, 'morning', 3, 4, 10),
(19, 'evening', 1, 4, 1),
(20, 'evening', 2, 4, 14),
(21, 'morning', 1, 5, 1),
(22, 'morning', 2, 5, 6),
(23, 'morning', 3, 5, 12),
(24, 'evening', 1, 5, 15),
(25, 'evening', 2, 5, 10);

-- 9. Diary entries (20)
INSERT INTO DiaryEntry (user_id, entry_date, redness, oiliness, breakout_count, note) VALUES
(1, '2026-12-08', 3, 8, 4, 'Oiliness increased during the afternoon.'),
(1, '2026-12-09', 3, 7, 3, 'Similar to yesterday.'),
(1, '2026-12-10', 2, 6, 3, 'Fewer visible breakouts.'),
(1, '2026-12-11', 2, 6, 2, 'Recorded before the evening routine.'),
(2, '2026-12-08', 4, 1, 0, 'Skin felt tight.'),
(2, '2026-12-09', 3, 1, 0, 'Noted mild dryness.'),
(2, '2026-12-10', 3, 2, 0, 'Less tightness today.'),
(2, '2026-12-11', 2, 2, 0, 'Recorded a comfortable feeling.'),
(3, '2026-12-08', 2, 5, 1, 'Baseline observation.'),
(3, '2026-12-09', 4, 5, 1, 'More redness noticed.'),
(3, '2026-12-10', 5, 4, 2, 'Logged sensitivity in the diary.'),
(3, '2026-12-11', 3, 4, 1, 'Redness score lower today.'),
(4, '2026-12-08', 6, 2, 0, 'Redness around cheeks.'),
(4, '2026-12-09', 5, 2, 0, 'Slightly less visible redness.'),
(4, '2026-12-10', 4, 2, 0, 'No new changes noted.'),
(4, '2026-12-11', 4, 3, 0, 'Evening diary entry.'),
(5, '2026-12-08', 1, 4, 0, 'Baseline observation.'),
(5, '2026-12-09', 1, 4, 0, 'No noticeable changes.'),
(5, '2026-12-10', 2, 3, 0, 'Mild redness recorded.'),
(5, '2026-12-11', 1, 3, 0, 'Skin looked similar to baseline.');

-- 10. User-concern associations (10)
INSERT INTO UserConcern (user_id, concern_id, severity_level) VALUES
(1, 1, 'Moderate'), (1, 6, 'High'),
(2, 4, 'High'), (2, 8, 'Moderate'),
(3, 2, 'Moderate'), (3, 7, 'Moderate'),
(4, 3, 'High'), (4, 8, 'Moderate'),
(5, 5, 'Mild'), (5, 2, 'Mild');

-- 11. Product-ingredient associations (60); positions are illustrative, not full formulas.
INSERT INTO ProductIngredient (product_id, ingredient_id, position) VALUES
(1, 1, 1), (1, 2, 2), (1, 9, 3), (1, 15, 4),
(2, 1, 1), (2, 2, 2), (2, 14, 3), (2, 17, 4),
(3, 1, 1), (3, 2, 2), (3, 4, 3), (3, 9, 4),
(4, 1, 1), (4, 2, 2), (4, 10, 3), (4, 11, 4),
(5, 1, 1), (5, 3, 2), (5, 14, 3), (5, 4, 4),
(6, 1, 1), (6, 13, 2), (6, 2, 3), (6, 20, 4),
(7, 11, 1), (7, 6, 2), (7, 20, 3), (7, 19, 4),
(8, 1, 1), (8, 7, 2), (8, 2, 3), (8, 15, 4),
(9, 1, 1), (9, 5, 2), (9, 3, 3), (9, 9, 4),
(10, 1, 1), (10, 16, 2), (10, 15, 3), (10, 19, 4),
(11, 1, 1), (11, 12, 2), (11, 2, 3), (11, 9, 4),
(12, 1, 1), (12, 11, 2), (12, 2, 3), (12, 20, 4),
(13, 1, 1), (13, 8, 2), (13, 2, 3), (13, 15, 4),
(14, 1, 1), (14, 18, 2), (14, 10, 3), (14, 9, 4),
(15, 1, 1), (15, 17, 2), (15, 16, 3), (15, 4, 4);

-- 12. Ingredient-concern associations (36); qualitative labels are demo data.
INSERT INTO IngredientConcern (ingredient_id, concern_id, effectiveness_level) VALUES
(2, 4, 'High'), (2, 8, 'High'),
(3, 2, 'Medium'), (3, 6, 'High'), (3, 7, 'Medium'),
(4, 4, 'High'), (4, 8, 'Medium'),
(5, 1, 'High'), (5, 6, 'Medium'), (5, 7, 'Medium'),
(6, 5, 'High'), (6, 7, 'Medium'),
(7, 2, 'Medium'), (7, 7, 'High'),
(8, 7, 'Medium'), (8, 8, 'Low'),
(9, 3, 'Medium'), (9, 4, 'Medium'),
(10, 8, 'High'), (10, 4, 'Medium'),
(11, 8, 'High'),
(12, 1, 'Medium'), (12, 2, 'Medium'), (12, 3, 'Medium'),
(13, 2, 'Medium'),
(14, 6, 'Medium'),
(15, 3, 'Medium'),
(16, 3, 'Medium'),
(18, 8, 'High'),
(19, 3, 'Low'),
(3, 1, 'Medium'), (3, 5, 'Medium'), (4, 5, 'Low'),
(5, 9, 'High'), (3, 9, 'Medium'), (14, 9, 'Medium');

-- 13. Ingredient conflicts (6); store each pair once, with smaller ID first.
INSERT INTO IngredientConflict (ingredient_id_1, ingredient_id_2, conflict_severity, note) VALUES
(5, 6, 'High', 'Demo warning: potential cumulative irritation.'),
(5, 7, 'High', 'Demo warning: combined exfoliating actives.'),
(6, 7, 'High', 'Demo warning: retinol and glycolic acid in one routine period.'),
(6, 8, 'Moderate', 'Demo warning: retinol and an exfoliating acid.'),
(7, 8, 'Moderate', 'Demo warning: two AHA exfoliants in one routine period.'),
(6, 13, 'Moderate', 'Demo warning: possible tolerability concern for some users; not an absolute incompatibility.');

COMMIT;
