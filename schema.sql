DROP DATABASE IF EXISTS SkincareDB;
CREATE DATABASE SkincareDB;
USE SkincareDB;

CREATE TABLE SkinType (
    skin_type_id INT AUTO_INCREMENT PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE SkinConcern (
    concern_id INT AUTO_INCREMENT PRIMARY KEY,
    concern_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE Brand (
    brand_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    country_of_origin VARCHAR(50)
);

CREATE TABLE Ingredient (
    ingredient_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    function_type VARCHAR(100),
    potency_level VARCHAR(50),
    warning_note TEXT
);

CREATE TABLE AppUser (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    age INT CHECK (age >= 0),
    skin_type_id INT NOT NULL,
    FOREIGN KEY (skin_type_id) REFERENCES SkinType(skin_type_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

CREATE TABLE Product (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL UNIQUE,
    category VARCHAR(50),
    price DECIMAL(10, 2) CHECK (price >= 0),
    size_ml INT CHECK (size_ml > 0),
    description TEXT,
    brand_id INT NOT NULL,
    FOREIGN KEY (brand_id) REFERENCES Brand(brand_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

CREATE TABLE Routine (
    routine_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    creation_date DATE NOT NULL,
    user_id INT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES AppUser(user_id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

CREATE TABLE RoutineStep (
    step_id INT AUTO_INCREMENT PRIMARY KEY,
    time_of_day VARCHAR(20) NOT NULL,
    step_order INT NOT NULL CHECK (step_order > 0),
    routine_id INT NOT NULL,
    product_id INT NOT NULL,
    FOREIGN KEY (routine_id) REFERENCES Routine(routine_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (product_id) REFERENCES Product(product_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT unique_routine_step_order UNIQUE (routine_id, time_of_day, step_order)
);

CREATE TABLE DiaryEntry (
    user_id INT NOT NULL,
    entry_date DATE NOT NULL,
    redness INT CHECK (redness BETWEEN 0 AND 10),
    oiliness INT CHECK (oiliness BETWEEN 0 AND 10),
    breakout_count INT CHECK (breakout_count >= 0),
    note TEXT,
    PRIMARY KEY (user_id, entry_date),
    FOREIGN KEY (user_id) REFERENCES AppUser(user_id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

CREATE TABLE UserConcern (
    user_id INT NOT NULL,
    concern_id INT NOT NULL,
    severity_level VARCHAR(50),
    PRIMARY KEY (user_id, concern_id),
    FOREIGN KEY (user_id) REFERENCES AppUser(user_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (concern_id) REFERENCES SkinConcern(concern_id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

CREATE TABLE ProductIngredient (
    product_id INT NOT NULL,
    ingredient_id INT NOT NULL,
    position INT CHECK (position > 0),
    PRIMARY KEY (product_id, ingredient_id),
    FOREIGN KEY (product_id) REFERENCES Product(product_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (ingredient_id) REFERENCES Ingredient(ingredient_id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

CREATE TABLE IngredientConcern (
    ingredient_id INT NOT NULL,
    concern_id INT NOT NULL,
    effectiveness_level VARCHAR(50),
    PRIMARY KEY (ingredient_id, concern_id),
    FOREIGN KEY (ingredient_id) REFERENCES Ingredient(ingredient_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (concern_id) REFERENCES SkinConcern(concern_id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

CREATE TABLE IngredientConflict (
    ingredient_id_1 INT NOT NULL,
    ingredient_id_2 INT NOT NULL,
    conflict_severity VARCHAR(50),
    note TEXT,
    PRIMARY KEY (ingredient_id_1, ingredient_id_2),
    FOREIGN KEY (ingredient_id_1) REFERENCES Ingredient(ingredient_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (ingredient_id_2) REFERENCES Ingredient(ingredient_id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

