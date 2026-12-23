PEOPLE = [
    {"name": "Meera Nair", "email": "meera@demo.test", "role": "manager"},
    {"name": "Daniel Costa", "email": "daniel@demo.test", "role": "manager"},
    {"name": "Rohan Iyer", "email": "rohan@demo.test", "role": "member"},
    {"name": "Sana Khan", "email": "sana@demo.test", "role": "member"},
    {"name": "Lena Fischer", "email": "lena@demo.test", "role": "member"},
    {"name": "Tomas Reyes", "email": "tomas@demo.test", "role": "member"},
    {"name": "Ishaan Gupta", "email": "ishaan@demo.test", "role": "member"},
]

# created, finished: days ago. finished is the day of the latest move and defaults to a third of created.
# due, moved_from: days from today (negative is in the past).
PROJECTS = [
    {
        "key": "HRB", "name": "Harbour Hotels booking site", "owner": "Meera", "team": ["Rohan", "Sana", "Lena"],
        "description": "Rebuild of the direct booking site before the spring season.",
        "tasks": [
            {"title": "Agree page list with the client", "status": "done", "who": ["Sana"], "created": 60, "finished": 52},
            {"title": "Design the room search screen", "status": "done", "who": ["Lena"], "created": 56, "finished": 45, "priority": "high"},
            {"title": "Build the room search", "status": "done", "who": ["Rohan"], "created": 44, "finished": 31, "priority": "high"},
            {"title": "Connect live room availability", "status": "in_progress", "who": ["Rohan"], "created": 24, "due": -4, "priority": "urgent",
             "description": "Read availability from the hotel system every five minutes and show sold-out rooms as unavailable.",
             "comment": "The test account expired. I have asked the hotel system vendor for a new one."},
            {"title": "Take card payments at checkout", "status": "in_review", "who": ["Rohan", "Sana"], "created": 18, "due": 2,
             "priority": "urgent", "blocked_by": "Connect live room availability",
             "description": "Payment must only be taken after availability is confirmed."},
            {"title": "Write booking confirmation email", "status": "done", "who": ["Sana"], "created": 20, "finished": 9},
            {"title": "Photograph the Goa property", "status": "blocked", "who": ["Lena"], "created": 16, "due": -2, "moved_from": -9,
             "comment": "The property is closed for repairs. The client will confirm a new date."},
            {"title": "Accessibility check on all forms", "status": "backlog", "created": 10, "due": 12},
            {"title": "Load test the search page", "status": "backlog", "who": ["Rohan"], "created": 6, "due": 9, "priority": "low"},
            {"title": "Fix currency shown on mobile", "status": "done", "who": ["Rohan"], "created": 5, "finished": 0, "priority": "high"},
        ],
    },
    {
        "key": "CLN", "name": "Clearline Clinics intranet", "owner": "Daniel", "team": ["Rohan", "Tomas", "Sana"],
        "description": "Staff handbook, rota and announcements for nine clinics.",
        "tasks": [
            {"title": "Interview clinic managers", "status": "done", "who": ["Sana"], "created": 58, "finished": 49},
            {"title": "Move the staff handbook over", "status": "done", "who": ["Tomas"], "created": 50, "finished": 38},
            {"title": "Build the rota page", "status": "in_progress", "who": ["Tomas"], "created": 26, "due": -1, "priority": "high"},
            {"title": "Set up staff sign-in", "status": "done", "who": ["Rohan"], "created": 40, "finished": 24, "priority": "urgent"},
            {"title": "Rota export for payroll", "status": "backlog", "who": ["Tomas"], "created": 14, "due": 5,
             "blocked_by": "Build the rota page"},
            {"title": "Announcement banner", "status": "in_review", "who": ["Rohan"], "created": 12, "due": 1},
            {"title": "Train two people per clinic", "status": "backlog", "who": ["Sana"], "created": 9, "due": 20},
            {"title": "Write the admin guide", "status": "backlog", "created": 9, "due": 16, "priority": "low"},
            {"title": "Correct phone numbers for the Pune clinic", "status": "done", "who": ["Sana"], "created": 6, "finished": 3},
        ],
    },
    {
        "key": "FRT", "name": "Freightway driver app", "owner": "Meera", "team": ["Rohan", "Lena"],
        "description": "Phone app that lets drivers confirm deliveries without paper.",
        "tasks": [
            {"title": "Ride along with two drivers", "status": "done", "who": ["Lena"], "created": 48, "finished": 41},
            {"title": "Prototype the delivery screen", "status": "done", "who": ["Lena"], "created": 40, "finished": 27},
            {"title": "Work offline and sync later", "status": "in_progress", "who": ["Rohan"], "created": 21, "due": -6, "priority": "urgent",
             "comment": "Syncing works for one delivery. Two edits to the same delivery still conflict."},
            {"title": "Capture a signature", "status": "done", "who": ["Rohan"], "created": 25, "finished": 16},
            {"title": "Hindi and Marathi translations", "status": "in_progress", "who": ["Lena"], "created": 13, "due": 3},
            {"title": "Photo proof of delivery", "status": "backlog", "who": ["Rohan"], "created": 8, "due": 10, "priority": "high"},
            {"title": "Pilot with ten drivers", "status": "backlog", "created": 8, "due": 24,
             "blocked_by": "Work offline and sync later"},
        ],
    },
    {
        "key": "OAK", "name": "Oakfield School fundraising", "owner": "Daniel", "team": ["Tomas", "Lena"],
        "description": "Campaign pages and donor thank-you emails for the library appeal.",
        "tasks": [
            {"title": "Draft the appeal story", "status": "done", "who": ["Lena"], "created": 35, "finished": 29},
            {"title": "Build the donation page", "status": "done", "who": ["Tomas"], "created": 32, "finished": 17, "priority": "high"},
            {"title": "Thank-you email for donors", "status": "in_review", "who": ["Tomas"], "created": 12, "due": 0},
            {"title": "Weekly total on the home page", "status": "in_progress", "who": ["Tomas"], "created": 7, "due": 4},
            {"title": "Collect parent quotes", "status": "backlog", "who": ["Lena"], "created": 6, "priority": "low"},
            {"title": "Check donation receipts", "status": "done", "who": ["Tomas"], "created": 11, "finished": 8},
        ],
    },
    {
        "key": "BRW", "name": "Brewhouse loyalty cards", "owner": "Meera", "team": ["Sana"], "archived": True,
        "description": "Finished engagement, kept for reference.",
        "tasks": [
            {"title": "Design the stamp card", "status": "done", "who": ["Sana"], "created": 65, "finished": 50},
            {"title": "Till integration notes", "status": "done", "who": ["Sana"], "created": 55, "finished": 36},
            {"title": "Second phase ideas", "status": "backlog", "created": 30, "due": -20},
        ],
    },
]
