<div align="center">

# 🎓 InternBridge

### Verified companies. Real student projects. Honest feedback.

*A web portal where students get free internships by showing real projects, and companies are checked before they can post.*

![Python](https://img.shields.io/badge/Python-3.10+-4f46e5?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-7c3aed?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-0f8a5f?style=for-the-badge&logo=sqlite&logoColor=white)
![Status](https://img.shields.io/badge/Status-Working%20Prototype-f59e0b?style=for-the-badge)

**[🌐 Live Demo](https://bindhushree.pythonanywhere.com)** · **[🐞 Report a Bug](../../issues)** · **[💡 Suggest a Feature](../../issues)**

</div>

---

## 🤔 Why InternBridge?

Finding an internship today has three big problems:

| 😟 The problem | ✅ How InternBridge fixes it |
|---|---|
| Fake companies post fake internships | Every company is **verified** before it can post anything |
| Students can't prove their skills | Students **upload real projects** and apply with them |
| Rejected students never learn why | Every rejection **must include a reason** |

---

## ✨ Features

### 🏢 For Companies
- Register with CIN, GSTIN, official email and website
- Upload photos of the **registration certificate** and the **signatory's ID / authorization letter**
- See live **verification checks** and the approval status
- Post **free internships** by domain (after approval)
- Review applicants and their projects, then **Shortlist, Select or Reject**

### 🎓 For Students
- Upload projects with a description, link and files
- Pick the **domain** each project belongs to
- Apply only to internships that **match your project's domain**
- Track every application: *applied → shortlisted → selected / rejected*
- Read the **company's reason and tips** if you aren't selected

### 🛡️ For Admins
- See every company with its documents in one place
- Review **automatic check results** (7 checks)
- **Approve** or **reject with a reason**

---

## 🔐 How Companies Are Verified

```
 Company registers + uploads documents
              │
              ▼
 ┌─────────────────────────────┐
 │  Layer 1: Automatic checks  │  CIN format · GSTIN format · official email
 │                             │  email matches website · documents uploaded
 └──────────────┬──────────────┘
              ▼
 ┌─────────────────────────────┐
 │  Layer 2: Admin review      │  Admin opens the document photos
 └──────────────┬──────────────┘
              ▼
 ┌─────────────────────────────┐
 │  Layer 3: Access control    │  Unverified companies cannot post
 └─────────────────────────────┘
```

> ⚠️ The automatic checks validate **formats**, not government records. A production system would also call the MCA and GST APIs.

---

## 🧰 Tech Stack

| Layer | Tools |
|---|---|
| 🎨 Frontend | HTML, CSS, Jinja templates |
| ⚙️ Backend | Python, Flask |
| 🗄️ Database | SQLite with Flask-SQLAlchemy |
| 🔑 Login | Flask-Login, hashed passwords |
| ☁️ Hosting | PythonAnywhere |
| 🔧 Version control | Git and GitHub |

---

## 🗂️ Project Structure

```
internship-portal/
├── app.py               # routes, database models, verification logic
├── requirements.txt     # Python packages
├── static/
│   └── style.css        # design
└── templates/           # all HTML pages
    ├── base.html        # shared layout and menu
    ├── home.html
    ├── login.html / register.html
    ├── company_register.html, company_dashboard.html
    ├── post_job.html, applicants.html
    ├── student_dashboard.html, jobs.html, my_applications.html
    └── admin.html
```

---

## 🚀 Run It Locally

You need **Python** and **Git** installed.

```bash
# 1. Download the project
git clone https://github.com/Bindhushree-CMRIT/internship-portal.git
cd internship-portal

# 2. Create a virtual environment
python -m venv venv

# 3. Turn it on
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac / Linux

# 4. Install the packages
pip install -r requirements.txt

# 5. Start the website
python app.py
```

Open **http://127.0.0.1:5000** in your browser. 🎉

The database and a default admin account are created automatically on the first run.

> 🔒 **Change the default admin password** before sharing your own deployment.

---

## 🎬 Try the Full Flow

1. 🏢 Register as a **Company** and submit the verification form
2. 🛡️ Log in as **Admin**, open the documents and click **Approve**
3. 🏢 Log back in as the company and **post an internship**
4. 🎓 Register as a **Student**, upload a project in the same domain and **apply**
5. 🏢 As the company, open **Applicants** and shortlist, select or reject with a reason
6. 🎓 As the student, open **My applications** to read the feedback

---

## 📸 Screenshots

| Home | Admin verification |
|---|---|
| ![Home](screenshots/home.png) | ![Admin](screenshots/admin.png) |

| Internships | Application feedback |
|---|---|
| ![Jobs](screenshots/jobs.png) | ![Feedback](screenshots/applications.png) |

---

## 🔒 Security

- Passwords are **hashed**, never stored as plain text
- **Role-based access**: students, companies and admins can only open their own pages
- Uploads accept only **PNG, JPG and PDF**, saved with safe file names
- Companies cannot reject a student **without giving a reason**
- Private folders (`venv`, `instance`, `uploads`) are kept out of the repository

---

## 🗺️ Roadmap

- [x] Company verification with documents
- [x] Student project upload by domain
- [x] Applications with mandatory feedback
- [x] Redesigned, responsive interface
- [ ] Verify CIN and GSTIN with government APIs
- [ ] Email notifications for status changes
- [ ] Keyword-based project to internship matching
- [ ] Student profile and resume page
- [ ] Production database and deployment

---

## 👩‍💻 About the Project

Built by **Bindhushree**, 2nd year, Department of AI & Data Science, **CMR Institute of Technology**, as a college project.

🎓 **Project guide:** Rinisha Bagaria

---

<div align="center">

⭐ If you found this project useful, give it a star!

</div>
