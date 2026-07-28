# 🛒 Product Management REST API

A multi-phase Spring Boot RESTful web application built to perform full Create, Read, Update, and Delete (CRUD) operations on Product entities. The project evolves from a basic in-memory data implementation into a clean layer-separated architecture, culminating in persistent database management powered by **Spring Data JPA** and **PostgreSQL**.

---

## ✨ Features

* **Full CRUD Functionality:**
  * **Create:** Add new products with automatically generated unique identifiers.
  * **Read:** Retrieve a complete catalog of products or look up specific items by ID.
  * **Update:** Modify existing product attributes (Name, Price, Quantity, Description).
  * **Delete:** Remove products from storage by ID.
* **Separation of Concerns Architecture:** Divided across Controller, Service, and Repository layers for high maintainability and testability.
* **Database Persistence:** Integrated with PostgreSQL using Hibernate/JPA for data persistence.
* **RESTful Standards:** Standard HTTP response status codes (`201 CREATED`, `200 OK`, `204 NO CONTENT`).

---

## 🛠️ Tech Stack

* **Backend Framework:** Spring Boot 3.x
* **Language:** Java 17+
* **Persistence & ORM:** Spring Data JPA / Hibernate
* **Database:** PostgreSQL
* **Tooling & Utilities:** Lombok, Maven
* **API Testing:** Postman
* **AI & Automation:** Developed and optimized using **Atoms AI** (Multi-agent AI platform)

---

## 📁 Architecture Overview

```text
src/main/java/com/example/product_crud_assignment/
├── Product.java             # JPA Entity model representing product data
├── ProductController.java   # REST Controller handling incoming HTTP requests
├── ProductService.java      # Service Interface defining business logic
├── ProductServiceImpl.java  # Service implementation containing CRUD logic
└── ProductRepository.java   # JPA Repository interface extending JpaRepository
