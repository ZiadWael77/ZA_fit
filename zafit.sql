-- phpMyAdmin SQL Dump
-- version 5.2.3
-- https://www.phpmyadmin.net/
--
-- مضيف: 127.0.0.1
-- وقت الجيل: 05 ديسمبر 2026 الساعة 20:48
-- إصدار الخادم: 10.11.19-MariaDB
-- نسخة PHP: 8.3.37

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- قاعدة بيانات: `zafit`
--

-- --------------------------------------------------------

--
-- بنية الجدول `admins`
--

CREATE TABLE `admins` (
  `id` int(11) NOT NULL,
  `username` varchar(64) NOT NULL,
  `email` varchar(120) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_at` datetime NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- إرجاع أو استيراد بيانات الجدول `admins`
--

INSERT INTO `admins` (`id`, `username`, `email`, `password_hash`, `created_at`) VALUES
(1, 'admin', 'admin@example.com', 'scrypt:32768:8:1$H2WkPsdT1k4Yugiw$70fdcacd9435dfe36aa82a997d088bf446f5724833492f1016bfd5f0bff7aab1e33ffe6efd285be3614d275c89ac2b2b82aa213ffbac9c901134548622225980', '2026-11-30 16:32:52');

-- --------------------------------------------------------

--
-- بنية الجدول `categories`
--

CREATE TABLE `categories` (
  `id` int(11) NOT NULL,
  `name_ar` varchar(100) NOT NULL,
  `slug` varchar(120) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- إرجاع أو استيراد بيانات الجدول `categories`
--

INSERT INTO `categories` (`id`, `name_ar`, `slug`) VALUES
(1, 'ملابس رجالية رياضية', 'mens-sportswear'),
(2, 'ملابس نسائية رياضية', 'womens-sportswear'),
(3, 'أجهزة ومعدات الجيم', 'gym-equipment'),
(4, 'إكسسوارات رياضية', 'sports-accessories');

-- --------------------------------------------------------

--
-- بنية الجدول `customers`
--

CREATE TABLE `customers` (
  `id` int(11) NOT NULL,
  `full_name` varchar(120) NOT NULL,
  `email` varchar(120) NOT NULL,
  `phone` varchar(20) NOT NULL,
  `governorate` varchar(60) DEFAULT NULL,
  `address` text DEFAULT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_at` datetime NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- إرجاع أو استيراد بيانات الجدول `customers`
--

INSERT INTO `customers` (`id`, `full_name`, `email`, `phone`, `governorate`, `address`, `password_hash`, `created_at`) VALUES
(1, 'Arafat Mohammad', 'unclearafaat@gmail.com', '01068361610', '(\'القاهرة\', 50)', NULL, 'scrypt:32768:8:1$OXAk4ReP0Kkk3sUL$e731a325cc464bb219b89ca588bc847dca1e6ebae41e180910fd521179a694254494497a82aae3e203abe61c932791ff7f157fa4a564a45f34ad830feebdbc0c', '2026-12-05 19:26:09');

-- --------------------------------------------------------

--
-- بنية الجدول `orders`
--

CREATE TABLE `orders` (
  `id` int(11) NOT NULL,
  `customer_name` varchar(120) NOT NULL,
  `customer_phone` varchar(20) NOT NULL,
  `governorate` varchar(60) NOT NULL,
  `address` text NOT NULL,
  `notes` text DEFAULT NULL,
  `payment_method` enum('COD','Vodafone Cash','InstaPay') NOT NULL,
  `shipping_cost` decimal(10,2) NOT NULL,
  `total_amount` decimal(10,2) NOT NULL,
  `status` enum('Pending','Confirmed','Shipped','Delivered','Cancelled') NOT NULL,
  `created_at` datetime NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- إرجاع أو استيراد بيانات الجدول `orders`
--

INSERT INTO `orders` (`id`, `customer_name`, `customer_phone`, `governorate`, `address`, `notes`, `payment_method`, `shipping_cost`, `total_amount`, `status`, `created_at`) VALUES
(1, 'Zizo Wael', '01069528251', 'أسوان', 'شارع مصطفى محمود متفرع من اكرم توفيق', 'رن على رقم 010 مش 011', 'COD', 100.00, 850.00, 'Pending', '2026-12-05 16:22:46');

-- --------------------------------------------------------

--
-- بنية الجدول `order_items`
--

CREATE TABLE `order_items` (
  `id` int(11) NOT NULL,
  `order_id` int(11) NOT NULL,
  `variant_id` int(11) NOT NULL,
  `quantity` int(11) NOT NULL,
  `unit_price` decimal(10,2) NOT NULL
) ;

--
-- إرجاع أو استيراد بيانات الجدول `order_items`
--

INSERT INTO `order_items` (`id`, `order_id`, `variant_id`, `quantity`, `unit_price`) VALUES
(1, 1, 1, 1, 750.00);

-- --------------------------------------------------------

--
-- بنية الجدول `products`
--

CREATE TABLE `products` (
  `id` int(11) NOT NULL,
  `category_id` int(11) NOT NULL,
  `name_ar` varchar(200) NOT NULL,
  `description_ar` text DEFAULT NULL,
  `base_price` decimal(10,2) NOT NULL,
  `specs_json` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`specs_json`)),
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL
) ;

--
-- إرجاع أو استيراد بيانات الجدول `products`
--

INSERT INTO `products` (`id`, `category_id`, `name_ar`, `description_ar`, `base_price`, `specs_json`, `is_active`, `created_at`) VALUES
(1, 1, 'تيشيرت رياضي', 'تيتشرت جامد طحن', 750.00, '{}', 1, '2026-12-05 14:53:31'),
(2, 1, 'شورت رياضي', 'شورت ضد المايه ضد النار ضد الحشرة ضد الفار', 800.00, '{\"material\": \"\\u0642\\u0637\\u0646\", \"weight\": \"250 \\u062c\\u0645\", \"usage_level\": \"\\u0645\\u0628\\u062a\\u062f\\u0626\", \"target_sport\": \"\\u062c\\u0631\\u064a\"}', 1, '2026-12-05 17:03:09');

-- --------------------------------------------------------

--
-- بنية الجدول `product_variants`
--

CREATE TABLE `product_variants` (
  `id` int(11) NOT NULL,
  `product_id` int(11) NOT NULL,
  `color_name_ar` varchar(50) NOT NULL,
  `color_hex` varchar(7) NOT NULL,
  `size` varchar(30) NOT NULL,
  `stock_quantity` int(11) NOT NULL,
  `image_url` varchar(500) DEFAULT NULL
) ;

--
-- إرجاع أو استيراد بيانات الجدول `product_variants`
--

INSERT INTO `product_variants` (`id`, `product_id`, `color_name_ar`, `color_hex`, `size`, `stock_quantity`, `image_url`) VALUES
(1, 1, 'أسود', '#000000', 'XL', 4, NULL),
(2, 2, 'أحمر', '#ff0000', 'XL', 20, NULL);

--
-- Indexes for dumped tables
--

--
-- فهارس للجدول `admins`
--
ALTER TABLE `admins`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `username` (`username`),
  ADD UNIQUE KEY `email` (`email`);

--
-- فهارس للجدول `categories`
--
ALTER TABLE `categories`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `name_ar` (`name_ar`),
  ADD UNIQUE KEY `ix_categories_slug` (`slug`);

--
-- فهارس للجدول `customers`
--
ALTER TABLE `customers`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `ix_customers_email` (`email`),
  ADD KEY `ix_customers_phone` (`phone`);

--
-- فهارس للجدول `orders`
--
ALTER TABLE `orders`
  ADD PRIMARY KEY (`id`),
  ADD KEY `ix_orders_status` (`status`),
  ADD KEY `ix_orders_created_at` (`created_at`),
  ADD KEY `ix_orders_customer_phone` (`customer_phone`);

--
-- فهارس للجدول `order_items`
--
ALTER TABLE `order_items`
  ADD PRIMARY KEY (`id`),
  ADD KEY `ix_order_items_order_id` (`order_id`),
  ADD KEY `ix_order_items_variant_id` (`variant_id`);

--
-- فهارس للجدول `products`
--
ALTER TABLE `products`
  ADD PRIMARY KEY (`id`),
  ADD KEY `ix_products_category_id` (`category_id`),
  ADD KEY `ix_products_is_active` (`is_active`);

--
-- فهارس للجدول `product_variants`
--
ALTER TABLE `product_variants`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `uq_variant_product_color_size` (`product_id`,`color_name_ar`,`size`),
  ADD KEY `ix_product_variants_product_id` (`product_id`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `admins`
--
ALTER TABLE `admins`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `categories`
--
ALTER TABLE `categories`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- AUTO_INCREMENT for table `customers`
--
ALTER TABLE `customers`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `orders`
--
ALTER TABLE `orders`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `order_items`
--
ALTER TABLE `order_items`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `products`
--
ALTER TABLE `products`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `product_variants`
--
ALTER TABLE `product_variants`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- القيود المفروضة على الجداول الملقاة
--

--
-- قيود الجداول `order_items`
--
ALTER TABLE `order_items`
  ADD CONSTRAINT `order_items_ibfk_1` FOREIGN KEY (`order_id`) REFERENCES `orders` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `order_items_ibfk_2` FOREIGN KEY (`variant_id`) REFERENCES `product_variants` (`id`);

--
-- قيود الجداول `products`
--
ALTER TABLE `products`
  ADD CONSTRAINT `products_ibfk_1` FOREIGN KEY (`category_id`) REFERENCES `categories` (`id`);

--
-- قيود الجداول `product_variants`
--
ALTER TABLE `product_variants`
  ADD CONSTRAINT `product_variants_ibfk_1` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
