# **Daily Aggregator**

### **"Daily Aggregator" — An API that aggregates learning logs and returns moving averages**

---

### **1. Goal**

Store learning logs (word count, study time) sent by language learning apps in chronological order,

and implement an API that returns summaries & moving averages for any period in **hourly/daily/monthly** units.

The algorithm/implementation method is flexible, but aim for a **working MVP** with minimal functionality.

---

### **2. Functional Requirements**

| **ID** | **Requirement** |
| --- | --- |
| **F1** | **Log Registration**POST /recordsjson Record learning word count and time
Server timestamp used if timestamp is omitted. |
| **F2** | **Aggregation Retrieval in any period in any granularity**
GET /users/{id}/summary Query parameters: from / to (ISO-8601),`granularity=hour` |
| **F3** | **Moving Average**is Simple Moving Average (SMA). null can be returned for the first n buckets. |
| **F4** | Consider **idempotence**for duplicate submissions from the same user. |
| **F5** | Consider multiple Timezone. |

---

### **3. Non-Functional Requirements (NFR)**

- Latency
- Ability to perform writes and reads in parallel

---

### **4. Technology Stack Constraints**

- **Python 3.10+**, **Django 4.2+** (Django REST Framework recommended)
- **PostgreSQL 15+** (date_trunc etc. can be used)
- External libraries optional (can use SQL/pure Python without pandas, etc.)

---

## **5. Template Project (minimal baseline)**

[Technical-Interview-Assignment-Langaku-Backend/general-assignment-template at main · mantra-inc/Technical-Interview-Assignment-Langaku-Backend](https://github.com/mantra-inc/Technical-Interview-Assignment-Langaku-Backend/tree/main/general-assignment-template)

*You may add tables, columns, or APIs as your algorithm requires.*

Feel free to edit or modify the structure, or not use it at all.

## **6. Deliverables**

1. **Working code** (Git repo or Zip)
    - Start with docker compose up **or** virtual-env + manage.py runserver.
2. **README.md** – Required items
    - Algorithm explanation (equations/pseudocode allowed)
    - 3 ideas for future accuracy improvements
3. **Automated tests** (pytest)
4. **API documentation** (OpenAPI YAML or Markdown tables, etc.)

---

### **7. Evaluation Criteria**

| **Weight** | **Item** | **Aspect** |
| --- | --- | --- |
| 25 % | **API & Modeling** | Endpoint design, schema validity, indexing |
| 25 % | **Aggregation Logic** | SQL/code efficiency, accuracy, SMA implementation |
| 20 % | **Code Quality** | Code Readability |
| 20 % | **Performance & Concurrency** | latency / duplicate prevention |
| 10 % | **Documentation** | Clarity, tradeoff explanation, improvement proposals |

---

## **8. Timeline**

- Submission expected within **1 week** of receipt (implementation/testing estimated at 1-2 hours).
- If you have any questions or need clarifications, please reach out to [yasuda@mantra.co.jp](mailto:yasuda@mantra.co.jp).

**Share the learning journey, one bucket at a time! 📈**