import psycopg2

class DatabaseManager:
    """Manages all database interactions for the PMS."""
    
    def __init__(self, dbname, user, password, host, port):
        self.conn = None
        self.cursor = None
        try:
            self.conn = psycopg2.connect(
                dbname="end_term",
                user="postgres",
                password="1230",
                host=host,
                port=port
            )
            self.conn.autocommit = True
            self.cursor = self.conn.cursor()
        except psycopg2.OperationalError as e:
            print(f"Error connecting to the database: {e}")
            raise e

    def __del__(self):
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()

    # --- Employee CRUD Operations ---

    def create_employee(self, name, is_manager=False):
        """CREATE a new employee."""
        self.cursor.execute("INSERT INTO employees (name, is_manager) VALUES (%s, %s) RETURNING employee_id;", (name, is_manager))
        return self.cursor.fetchone()[0]

    def get_employees(self):
        """READ all employees."""
        self.cursor.execute("SELECT employee_id, name, is_manager FROM employees;")
        return self.cursor.fetchall()
    
    def get_employee_by_id(self, employee_id):
        """READ an employee by their ID."""
        self.cursor.execute("SELECT employee_id, name, is_manager FROM employees WHERE employee_id = %s;", (employee_id,))
        return self.cursor.fetchone()

    # --- Goal CRUD Operations ---

    def create_goal(self, employee_id, goal_description, due_date, manager_id):
        """CREATE a new goal."""
        self.cursor.execute("INSERT INTO goals (employee_id, goal_description, due_date, manager_id) VALUES (%s, %s, %s, %s) RETURNING goal_id;", (employee_id, goal_description, due_date, manager_id))
        return self.cursor.fetchone()[0]

    def read_goals(self, employee_id=None):
        """READ goals, optionally filtered by employee ID."""
        if employee_id:
            self.cursor.execute("SELECT goal_id, goal_description, due_date, status, employee_id FROM goals WHERE employee_id = %s ORDER BY due_date DESC;", (employee_id,))
        else:
            self.cursor.execute("SELECT goal_id, goal_description, due_date, status, employee_id FROM goals ORDER BY due_date DESC;")
        return self.cursor.fetchall()

    def update_goal_status(self, goal_id, new_status):
        """UPDATE a goal's status."""
        self.cursor.execute("UPDATE goals SET status = %s WHERE goal_id = %s;", (new_status, goal_id))
        return self.cursor.rowcount > 0

    def delete_goal(self, goal_id):
        """DELETE a goal."""
        self.cursor.execute("DELETE FROM goals WHERE goal_id = %s;", (goal_id,))
        return self.cursor.rowcount > 0

    # --- Task CRUD Operations ---

    def create_task(self, goal_id, task_description):
        """CREATE a new task."""
        self.cursor.execute("INSERT INTO tasks (goal_id, task_description) VALUES (%s, %s) RETURNING task_id;", (goal_id, task_description,))
        return self.cursor.fetchone()[0]

    def read_tasks_for_goal(self, goal_id):
        """READ all tasks for a specific goal."""
        self.cursor.execute("SELECT task_id, task_description, is_approved FROM tasks WHERE goal_id = %s;", (goal_id,))
        return self.cursor.fetchall()
        
    def approve_task(self, task_id):
        """UPDATE a task to be approved."""
        self.cursor.execute("UPDATE tasks SET is_approved = TRUE WHERE task_id = %s;", (task_id,))
        return self.cursor.rowcount > 0
    
    def delete_task(self, task_id):
        """DELETE a task."""
        self.cursor.execute("DELETE FROM tasks WHERE task_id = %s;", (task_id,))
        return self.cursor.rowcount > 0

    # --- Feedback CRUD Operations ---

    def create_feedback(self, goal_id, manager_id, feedback_text):
        """CREATE new feedback for a goal."""
        self.cursor.execute("INSERT INTO feedback (goal_id, manager_id, feedback_text) VALUES (%s, %s, %s) RETURNING feedback_id;", (goal_id, manager_id, feedback_text))
        return self.cursor.fetchone()[0]

    def read_feedback_for_goal(self, goal_id):
        """READ all feedback for a specific goal."""
        self.cursor.execute("SELECT feedback_id, feedback_text, feedback_date FROM feedback WHERE goal_id = %s ORDER BY feedback_date DESC;", (goal_id,))
        return self.cursor.fetchall()

    def read_all_feedback_for_employee(self, employee_id):
        """READ all feedback for an employee across all their goals."""
        self.cursor.execute("""
            SELECT f.feedback_id, f.feedback_text, f.feedback_date, g.goal_description
            FROM feedback f
            JOIN goals g ON f.goal_id = g.goal_id
            WHERE g.employee_id = %s
            ORDER BY f.feedback_date DESC;
        """, (employee_id,))
        return self.cursor.fetchall()

    # --- Business Insights ---
    def get_business_insights(self):
        """Gathers aggregate insights from the database."""
        insights = {}
        
        # COUNT: Total Goals
        self.cursor.execute("SELECT COUNT(*) FROM goals;")
        insights['total_goals'] = self.cursor.fetchone()[0]
        
        # COUNT: Completed Goals
        self.cursor.execute("SELECT COUNT(*) FROM goals WHERE status = 'Completed';")
        insights['completed_goals'] = self.cursor.fetchone()[0]
        
        # AVG: Average days to complete a goal (requires a more complex query, but we can do a simpler count here)
        # For simplicity, we can show the number of goals in progress
        self.cursor.execute("SELECT COUNT(*) FROM goals WHERE status = 'In Progress';")
        insights['goals_in_progress'] = self.cursor.fetchone()[0]

        # MIN: Oldest due date for an in-progress goal
        self.cursor.execute("SELECT MIN(due_date) FROM goals WHERE status = 'In Progress';")
        insights['oldest_due_date'] = self.cursor.fetchone()[0]
        
        # MAX: Furthest due date for any goal
        self.cursor.execute("SELECT MAX(due_date) FROM goals;")
        insights['furthest_due_date'] = self.cursor.fetchone()[0]
        
        return insights