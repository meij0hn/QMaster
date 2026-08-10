# TECHNICAL SPECIFICATION DOCUMENT (TSD)
**Project Name:** Q-Master (Queue Management System)  
**Document Version:** 1.0  
**Target Environment:** Backend System  

## 1. Project Overview
**Q-Master** adalah aplikasi manajemen antrian *real-time* berskala *enterprise*. Sistem ini dirancang untuk menangani alur antrian dari pencetakan tiket (berbasis QR Code) hingga pemanggilan di layar (*display*), dilengkapi dengan sistem manajemen pengguna (RBAC) yang mendukung multi-cabang.

**Core Features:**
1. **Ticket Generation:** Pencetakan nomor antrian beserta *QR Code/Barcode*.
2. **Queue Display Management:** Pengaturan *Show Title* dan penyesuaian Logo Instansi.
3. **Queue Flow Control:** Manajemen status antrian (Menunggu, Terpanggil, Terkonfirmasi).
4. **Role-Based Access Control (RBAC):** Manajemen hak akses pengguna (Admin, Operator) dan dukungan multi-cabang.

---

## 2. Technology Stack
* **Backend Framework:** FastAPI (Python)
* **Database:** PostgreSQL
* **Database Driver:** `asyncpg` (Asynchronous Database Connection)
* **ORM (Object-Relational Mapping):** SQLModel / SQLAlchemy 2.0
* **Authentication:** JWT (JSON Web Tokens)
* **Architecture Pattern:** Domain-Driven Design (Feature-Based)

---

## 3. System Architecture & Folder Structure
Proyek menggunakan arsitektur **Domain-Based** untuk memisahkan *concern* bisnis. Setiap domain memiliki *Router*, *Schema* (DTO), *Service* (Business Logic), dan *Model* (Database Entity) sendiri-sendiri.

```text
q_master_backend/
├── app/
│   ├── main.py              # Entry point aplikasi FastAPI
│   ├── core/                # Core configurations
│   │   ├── config.py        # Environment variables & Settings
│   │   ├── database.py      # Async Engine & Session maker (asyncpg)
│   │   ├── security.py      # JWT Auth & Password Hashing
│   │   └── base_model.py    # Class AuditBase (created_by, modified_date, dll)
│   │
│   ├── domains/             # Feature Modules
│   │   ├── auth/            # JWT Generation, Login, Refresh Token
│   │   ├── backoffice/      # RBAC, User Management, Password History
│   │   ├── queues/          # Queue Transactions (t_queues)
│   │   └── settings/        # App Configuration (m_queue_settings)
│   │
│   └── tests/               # Pytest modules
├── alembic/                 # Database Migration (Alembic)
├── requirements.txt         # Dependencies
└── .env                     # Environment variables
```

---

## 4. Database Design
Database menggunakan **PostgreSQL** dengan seluruh tabel berada di schema `public`. Konvensi yang berlaku:
* **Audit Columns (`AuditBase`):** hampir semua tabel master/transaksi membawa kolom `created_by`, `created_date`, `modified_by`, `modified_date`, dan `is_deleted`.
* **Soft Delete:** penghapusan data dilakukan dengan flag `is_deleted = true` (bukan `DELETE` fisik).
* **Tanpa FK Constraint:** relasi antar tabel dijaga di level aplikasi dan dioptimalkan lewat index (mengikuti konvensi sistem backoffice referensi).
* **Penamaan:** prefix `m_` untuk tabel master, `t_` untuk tabel transaksi.

Sumber kebenaran skema: `app/domains/*/models.py` dan migration `alembic/versions/20260808_0001_initial_schema.py`.

### 4.1 Domain Backoffice (RBAC)

#### `m_user_portal` — Master pengguna (Admin/Operator)
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigserial (PK) | Primary key |
| username | varchar(50) NOT NULL | Username login |
| password | varchar(60) | Hash bcrypt |
| email | varchar(100) | Email pengguna |
| fullname | varchar | Nama lengkap |
| identification_type | varchar | Jenis identitas (KTP/SIM/dll) |
| identification_number | varchar | Nomor identitas |
| phone_number | varchar | Nomor telepon |
| gender | varchar(10) | Jenis kelamin |
| branch_code | varchar(50) | Cabang tempat user terdaftar |
| user_type | varchar(100) | Tipe user portal |
| user_status | varchar(50) | Status user |
| is_active | bool | Flag aktif |
| is_waiting_approval | bool | Menunggu approval (maker-checker) |
| first_login | int8 | Flag login pertama |
| token | varchar(100) | Access token aktif |
| refresh_token | varchar(100) | Refresh token aktif |
| expire_refresh_token | int8 | Masa berlaku refresh token |
| failed_login_attempt | int8 | Jumlah percobaan login gagal |
| success_login_last_date | timestamp | Login sukses terakhir |
| failed_login_last_date | timestamp | Login gagal terakhir |
| last_change_password | timestamp NOT NULL DEFAULT now() | Ganti password terakhir |
| modified_username_date | timestamp | Riwayat ubah username |
| modified_username_success_count | int8 | Jumlah sukses ubah username |
| modified_username_failed_count | int8 | Jumlah gagal ubah username |
| modified_reason | varchar(100) | Alasan perubahan |
| deleted_date | timestamp | Waktu soft-delete |
| *audit columns* | | created_by/date, modified_by/date, is_deleted |

#### `m_role` — Master role
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigserial (PK) | Primary key |
| name | varchar(30) NOT NULL | Nama role (Admin, Operator) |
| description | varchar(255) | Deskripsi role |
| user_type | varchar(100) | Tipe user pemilik role |
| is_active | bool | Flag aktif |
| is_waiting_approval | bool | Menunggu approval |
| *audit columns* | | created_by/date (varchar 100), modified_by/date, is_deleted |

#### `m_user_role` — Pivot user ↔ role
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigserial (PK) | Primary key |
| user_id | int8 | Ref. `m_user_portal.id` |
| role_id | int8 | Ref. `m_role.id` |

#### `m_privilege` — Master privilege / menu (hierarkis)
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigserial (PK) | Primary key |
| parent_id | int8 | Ref. `m_privilege.id` (menu induk) |
| name | varchar(100) | Nama privilege/menu |
| route_name | varchar(100) | Nama route di frontend |
| method | varchar(100) | HTTP method (GET/POST/PUT/DELETE) |
| endpoint | varchar(100) | Path endpoint API |
| user_type | varchar(100) | Tipe user pemilik privilege |
| order | int4 | Urutan tampil menu |
| *audit columns* | | created_by/date (varchar 100), modified_by/date, is_deleted |

#### `m_role_privilege` — Pivot role ↔ privilege
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigserial (PK) | Primary key |
| privilege_id | int8 NOT NULL | Ref. `m_privilege.id` |
| role_id | int8 NOT NULL | Ref. `m_role.id` |

#### `t_password_history` — Riwayat password
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigserial (PK) | Primary key |
| user_id | int8 NOT NULL | Ref. `m_user_portal.id` |
| value | varchar(60) NOT NULL | Hash password lama |
| created_by | varchar(50) NOT NULL | Pembuat record |
| created_date | timestamp NOT NULL | Waktu dibuat |

### 4.2 Domain Settings

#### `m_branch` — Master cabang
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigserial (PK) | Primary key |
| branch_code | varchar(50) NOT NULL UNIQUE | Kode cabang |
| branch_name | varchar(100) NOT NULL | Nama cabang |
| address | varchar(255) | Alamat cabang |
| is_active | bool | Flag aktif |
| *audit columns* | | created_by/date, modified_by/date, is_deleted |

#### `m_queue_settings` — Konfigurasi tampilan antrian per cabang
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigserial (PK) | Primary key |
| branch_code | varchar(50) NOT NULL | Ref. `m_branch.branch_code` |
| show_title | varchar(255) | Judul di layar display |
| logo_path | varchar(255) | Path/URL logo instansi |
| queue_prefix | varchar(10) | Prefix nomor antrian (mis. "A") |
| is_active | bool | Flag aktif |
| *audit columns* | | created_by/date, modified_by/date, is_deleted |

### 4.3 Domain Queues

#### `t_queues` — Transaksi antrian
| Kolom | Tipe | Keterangan |
|---|---|---|
| id | bigserial (PK) | Primary key |
| queue_number | varchar(20) NOT NULL | Nomor antrian (mis. "A-001") |
| queue_date | date NOT NULL | Tanggal antrian |
| branch_code | varchar(50) NOT NULL | Ref. `m_branch.branch_code` |
| ticket_code | varchar(100) NOT NULL UNIQUE | Kode unik tiket (isi QR Code) |
| status | varchar(20) NOT NULL DEFAULT 'WAITING' | WAITING / CALLED / CONFIRMED |
| called_date | timestamp | Waktu dipanggil |
| called_by | varchar(50) | Operator yang memanggil |
| confirmed_date | timestamp | Waktu konfirmasi selesai |
| counter_number | int4 | Nomor loket pemanggil |
| *audit columns* | | created_by/date, modified_by/date, is_deleted |

### 4.4 Index Penting
* **Login case-insensitive:** `lower(username)` dan `lower(email)` + `is_deleted` di `m_user_portal`.
* **Refresh token lookup:** index `refresh_token` di `m_user_portal`.
* **Otorisasi:** index `(endpoint, user_type)` dan `(is_deleted, user_type, parent_id, "order")` di `m_privilege`.
* **Antrian harian:** index komposit `(queue_date, branch_code, status, is_deleted)` di `t_queues`; `ticket_code` unique untuk scan QR.

### 4.5 Relasi Logis
```text
m_user_portal ──< m_user_role >── m_role ──< m_role_privilege >── m_privilege (self-ref parent_id)
m_user_portal ──< t_password_history
m_branch.branch_code ──< m_user_portal / m_queue_settings / t_queues
```

---

## 5. API Route Design (High-Level)
Seluruh endpoint berada di bawah prefix **`/api/v1`**. Endpoint bertanda 🔒 membutuhkan JWT Access Token; otorisasi granular dicek terhadap `m_privilege` (kombinasi `method` + `endpoint` sesuai role user).

### 5.1 Authentication (`/api/v1/auth`)
| Method | Endpoint | Deskripsi | Akses |
|---|---|---|---|
| POST | `/auth/login` | Menerima kredensial, mengembalikan Access Token & Refresh Token | Public |
| POST | `/auth/refresh` | Memperbarui Access Token via Refresh Token | Public |
| POST | `/auth/logout` | Revoke access & refresh token aktif | 🔒 |

### 5.2 User Management (`/api/v1/users`, `/api/v1/roles`, `/api/v1/privileges`)
| Method | Endpoint | Deskripsi | Akses |
|---|---|---|---|
| GET | `/users` | List semua operator/admin (filter `branch_code`) | 🔒 Admin |
| POST | `/users` | Registrasi pengguna baru | 🔒 Admin |
| GET | `/users/{id}` | Detail pengguna | 🔒 Admin |
| PUT | `/users/{id}` | Update data pengguna | 🔒 Admin |
| DELETE | `/users/{id}` | Soft-delete pengguna | 🔒 Admin |
| POST | `/users/{id}/roles` | Assign role ke pengguna | 🔒 Admin |
| GET | `/roles` | List role & hak akses | 🔒 Admin |
| POST | `/roles` | Buat role baru | 🔒 Admin |
| GET | `/privileges` | List privilege/menu sesuai role user (untuk sidebar) | 🔒 |

### 5.3 Queue Settings (`/api/v1/settings`)
| Method | Endpoint | Deskripsi | Akses |
|---|---|---|---|
| GET | `/settings` | Mengambil konfigurasi aktif (Logo, Show Title) | 🔒 |
| PUT | `/settings` | Memperbarui konfigurasi | 🔒 Admin |

### 5.4 Queue Operations (`/api/v1/queues`)
| Method | Endpoint | Deskripsi | Akses |
|---|---|---|---|
| POST | `/queues/print` | Generate tiket baru, kembalikan data cetak (PDF/format cetak + QR) | Public (mesin tiket) |
| GET | `/queues` | List antrian aktif hari ini per cabang (panel operator) | 🔒 Operator |
| PUT | `/queues/{id}/call` | Ubah status → `CALLED`, broadcast ke layar display | 🔒 Operator |
| PUT | `/queues/{id}/confirm` | Ubah status → `CONFIRMED` (selesai dilayani) | 🔒 Operator |
| GET | `/queues/display` | Data layar antrian — polling, atau inisialisasi/upgrade ke WebSocket | Public (layar display) |