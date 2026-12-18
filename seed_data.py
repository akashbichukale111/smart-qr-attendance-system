"""Real MCA-I (Batch 2025-27) data from the VIIT mentor-mentee list and the Semester-I timetable."""

# (username, name, short, phone, is_admin)
FACULTY = [
    ("mayank",  "Dr. Mayank Kothawade",   "MK", None,         True),   # HoD, MCA
    ("ajit",    "Dr. Ajit Adsul",         "AA", "9561095998", False),
    ("anil",    "Prof. Anil Shrivastava", "AS", "9970204022", False),  # class coordinator
    ("pallavi", "Prof. Pallavi Kadam",    "PK", "8600050380", False),
    ("reshma",  "Prof. Reshma Babar",     "RB", "8862055730", False),
    ("pravin",  "Prof. Pravin Bagal",     "PB", None,         False),
    ("namrata", "Prof. Namrata Pansare",  "NP", None,         False),
    ("payal",   "Prof. Payal Choudhar",   "PC", None,         False),
]

# mentor short code -> (first roll, last roll)
MENTOR_RANGES = {"AA": (1, 16), "AS": (17, 31), "PK": (32, 46), "RB": (47, 61)}

STUDENTS = [
    "Ahiwale Sakshi Subhash", "Arbune Namrata Daulatrao", "Atole Nimish Bandu",
    "Bhalerao Prathamesh Shivprasad", "Bhapkar Pooja Santosh", "Bhosale Bhumi Pandurang",
    "Bhosale Pranali Sambhaji", "Bichukale Akash Sadashiv", "Birajdar Vaishnavi Arjun",
    "Budhavale Renuka Shankar", "Chavan Sakshi Sanjay", "Chaudhary Manjiri Sanjay",
    "Dange Saniya Hamid", "Deshpande Shreyash Ramchandra", "Dhotre Parshuram Prabhakar",
    "Dhumal Sanika Nandkumar", "Dighe Kumar Santosh", "Gandhale Abhijit Sandip",
    "Gardi Dipti Subhash", "Hedau Shubham Diliprao", "Holkar Devyani Deepak",
    "Jadhav Bhavesh Malhari", "Jadhav Gaurav Kishor", "Jadhav Mahesh Khanderao",
    "Jadhav Mayur Gajanan", "Jadhav Parth Vikas", "Jadhav Pritam Vilas",
    "Jadhav Riddhi Sushil", "Jadhav Shreya Anil", "Kadam Manasi Shrinath",
    "Khalate Chaitanya Rajendra", "Khandare Abhishek Omprakash", "Khater Snehal Vinod",
    "Khomane Aknkasha Anil", "Khule Neha Navnathrao", "Kshirsagar Pratiksha Rajendra",
    "Kulkarni Sanika Balchandra", "Kumari Shrinivas Hanumantu", "Kure Harshvardhan Kamlakar",
    "Lokhande Sanjana Suhas", "Mahamulkar Neha Vidhyadhar", "Mane Nikita Sanjay",
    "More Pramod Ashok", "Nagmode Pankaj Limbaji", "Nale Atharva Popat",
    "Patil Aditya Datta", "Patil Aditya Datta", "Patil Shweta Ramdas",
    "Phadtare Aniket Jitendra", "Ranaware Ayush Ajit", "Rathode Vaishnavi Vyankat",
    "Sawant Urmila Ganpat", "Shirke Sakshi Rajendra", "Shinde Aartee Aravind",
    "Shinde Mayuri Sanjay", "Shinde Ritesh Rajabhau", "Shinde Samruddhi Bhaiya",
    "Suryawanshi Aditya Shivaji", "Sutar Kaumudi Sharangdhar", "Tamboli Tanjila Samir",
    "Thakar Tanaya Dadasaheb",
]  # index + 1 == roll number (61 students)

# code, name, kind
SUBJECTS = [
    ("PP",    "Python Programming", "theory"),
    ("DSA",   "Data Structures and Algorithms", "theory"),
    ("ADBMS", "Advanced DBMS", "theory"),
    ("BS",    "Business Statistics", "theory"),
    ("SEPM",  "Software Engg. & Project Mgmt.", "theory"),
    ("ICS",   "Introduction to Cyber Security", "theory"),
    ("PPL",   "Practical - Python Programming", "practical"),
    ("DSAL",  "Practical - Data Structures & Algorithms", "practical"),
    ("MINI",  "Mini Project", "project"),
    ("IKS",   "IKS", "theory"),
    ("HR1",   "HR I", "theory"),
    ("IS1",   "IS I", "theory"),
    ("SS1",   "Soft Skills - I", "theory"),
    ("TNP",   "T & P Activity", "activity"),
    ("SDA",   "SDA / Guest Session", "activity"),
    ("LIB",   "Library Activity", "activity"),
    ("MNT",   "Mentoring", "activity"),
    ("SPT",   "Sports", "activity"),
]

PERIODS = {1: ("09:00", "10:00"), 2: ("10:30", "11:30"), 3: ("11:30", "12:30"),
           4: ("13:30", "14:30"), 5: ("14:30", "15:30"), 6: ("15:30", "16:30")}
BREAKS = [("10:00", "10:30", "Tea Break"), ("12:30", "13:30", "Lunch Break")]

# day (0=Mon), period, subject, teacher, co-teacher, room, note
# Activity slots (T&P, SDA, Library, Mentoring, Sports) have no named faculty in the timetable,
# so they are given to the class coordinator (Prof. Anil Shrivastava). Admin can change this.
TIMETABLE = [
    (0, 1, "DSA", "NP", None, "C-5", None),
    (0, 2, "DSAL", "NP", None, "LAB-3", "Practical"),
    (0, 3, "DSAL", "NP", None, "LAB-3", "Batch split"),
    (0, 3, "PPL", "PB", None, "LAB-3", "Batch split"),
    (0, 4, "PPL", "PB", None, "LAB-3", "Practical"),
    (0, 5, "BS", "PC", None, "C-5", None),
    (0, 6, "TNP", "AS", None, "C-5", None),

    (1, 1, "DSA", "NP", None, "C-5", None),
    (1, 2, "PP", "PB", None, "C-5", None),
    (1, 3, "ADBMS", "PB", None, "C-5", None),
    (1, 4, "ICS", "MK", None, "C-5", None),
    (1, 5, "SS1", "AA", None, "C-5", None),
    (1, 6, "HR1", "AS", None, "C-5", None),

    (2, 1, "DSA", "NP", None, "C-5", None),
    (2, 2, "ICS", "MK", None, "C-5", None),
    (2, 3, "SEPM", "AS", None, "C-5", None),
    (2, 4, "PP", "PB", None, "C-5", None),
    (2, 5, "IS1", "PB", None, "C-5", None),
    (2, 6, "MNT", "AS", None, "C-5", None),

    (3, 1, "SEPM", "AS", None, "C-5", None),
    (3, 2, "BS", "PC", None, "C-5", None),
    (3, 3, "BS", "PC", None, "C-5", None),
    (3, 4, "ADBMS", "PB", None, "C-5", None),
    (3, 5, "LIB", "AS", None, "Library", None),
    (3, 6, "MINI", "MK", "AS", "LAB-3", "Project"),

    (4, 1, "PP", "PB", None, "C-5", None),
    (4, 2, "ADBMS", "PB", None, "C-5", None),
    (4, 3, "SEPM", "AS", None, "C-5", None),
    (4, 4, "ICS", "MK", None, "C-5", None),
    (4, 5, "MINI", "MK", "AS", "LAB-3", "Project"),
    (4, 6, "MINI", "MK", "AS", "LAB-3", "Project"),

    (5, 1, "IKS", "MK", None, "C-5", None),
    (5, 2, "TNP", "AS", None, "C-5", None),
    (5, 3, "SDA", "AS", None, "C-5", None),
    (5, 4, "SDA", "AS", None, "C-5", None),
    (5, 5, "SPT", "AS", None, "Ground", None),
    (5, 6, "SPT", "AS", None, "Ground", None),
]
