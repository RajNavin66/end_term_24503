import streamlit as st
from datetime import date
from backend_fin import DatabaseManager

# --- Streamlit Page Configuration ---
st.set_page_config(
    page_title="PMS - Performance Management System",
    page_icon="⭐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Database Connection ---
@st.cache_resource
def get_db_manager():
    """Establishes a cached connection to the database."""
    try:
        # Update these with your PostgreSQL credentials
        return DatabaseManager(
            dbname="pms_db",
            user="your_username",
            password="your_password",
            host="localhost",
            port="5432"
        )
    except Exception as e:
        st.error(f"Failed to connect to the database. Please check your credentials and ensure the database is running. Error: {e}")
        st.stop()

db = get_db_manager()

# --- User Authentication (Simplified) ---
if 'logged_in_user' not in st.session_state:
    st.session_state.logged_in_user = None

def login_form():
    """Displays a simplified login form."""
    st.sidebar.header("Login")
    all_employees = db.get_employees()
    employee_names = [emp[1] for emp in all_employees]
    selected_name = st.sidebar.selectbox("Select your name", employee_names)
    
    if st.sidebar.button("Login"):
        employee_data = next((emp for emp in all_employees if emp[1] == selected_name), None)
        if employee_data:
            st.session_state.logged_in_user = {
                "id": employee_data[0],
                "name": employee_data[1],
                "is_manager": employee_data[2]
            }
            st.sidebar.success(f"Logged in as {selected_name}!")
            st.rerun()

# --- Main Application Logic ---
def main_app():
    user = st.session_state.logged_in_user
    st.title(f"Welcome, {user['name']}! 👋")
    
    # Navigation
    menu_options = ["Home", "My Goals & Tasks", "Feedback & History", "Business Insights"]
    if user['is_manager']:
        menu_options.insert(1, "Manage Team Goals")
    
    st.sidebar.header("Navigation")
    selection = st.sidebar.radio("Go to", menu_options)
    
    # --- Home Page ---
    if selection == "Home":
        st.header("Dashboard")
        st.write("This is a simple dashboard to track team performance. Use the navigation to get started.")

    # --- Manager's Section: Manage Team Goals ---
    elif selection == "Manage Team Goals" and user['is_manager']:
        st.header("Team Goal Management")
        
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Set a New Goal")
            all_employees = db.get_employees()
            employees_list = {emp[1]: emp[0] for emp in all_employees if not emp[2]} # Exclude managers
            selected_employee_name = st.selectbox("Select Employee", list(employees_list.keys()))
            employee_id = employees_list[selected_employee_name]
            
            goal_desc = st.text_area("Goal Description")
            due_date = st.date_input("Due Date", date.today())
            
            if st.button("Set Goal"):
                if goal_desc and due_date:
                    goal_id = db.create_goal(employee_id, goal_desc, due_date, user['id'])
                    st.success(f"Goal for {selected_employee_name} created with ID: {goal_id}!")
                else:
                    st.error("Please enter a goal description.")

        with col2:
            st.subheader("Update Goal Status")
            all_goals = db.read_goals()
            goal_options = {f"ID {g[0]}: {g[1]} ({g[3]})": g[0] for g in all_goals}
            selected_goal_str = st.selectbox("Select Goal to Update", list(goal_options.keys()))
            if selected_goal_str:
                selected_goal_id = goal_options[selected_goal_str]
                new_status = st.selectbox("Select New Status", ['Draft', 'In Progress', 'Completed', 'Cancelled'])
                if st.button("Update Status"):
                    if db.update_goal_status(selected_goal_id, new_status):
                        st.success(f"Goal ID {selected_goal_id} status updated to '{new_status}'")
                    else:
                        st.error("Failed to update goal status.")
        
        st.divider()
        st.subheader("Provide Feedback")
        all_goals = db.read_goals()
        feedback_goal_options = {f"ID {g[0]}: {g[1]} ({g[3]})": g[0] for g in all_goals}
        selected_goal_for_feedback_str = st.selectbox("Select Goal for Feedback", list(feedback_goal_options.keys()))
        if selected_goal_for_feedback_str:
            selected_goal_for_feedback_id = feedback_goal_options[selected_goal_for_feedback_str]
            feedback_text = st.text_area("Your Feedback")
            if st.button("Submit Feedback"):
                if feedback_text:
                    db.create_feedback(selected_goal_for_feedback_id, user['id'], feedback_text)
                    st.success("Feedback submitted successfully!")
                else:
                    st.error("Feedback cannot be empty.")
    
    # --- Employee's Section: My Goals & Tasks ---
    elif selection == "My Goals & Tasks":
        st.header("My Goals & Tasks")
        my_goals = db.read_goals(employee_id=user['id'])
        
        if not my_goals:
            st.info("You currently have no goals. Please check with your manager.")
        else:
            for goal in my_goals:
                goal_id, description, due_date, status, _ = goal
                
                with st.expander(f"Goal: {description} (Status: {status}) | Due: {due_date.strftime('%Y-%m-%d')}"):
                    # Tasks
                    st.subheader("Tasks")
                    tasks = db.read_tasks_for_goal(goal_id)
                    if tasks:
                        for task in tasks:
                            task_id, task_desc, is_approved = task
                            approval_status = "✅ Approved" if is_approved else "❌ Not Approved"
                            st.write(f"- {task_desc} ({approval_status})")
                            if user['is_manager'] and not is_approved:
                                if st.button(f"Approve Task {task_id}", key=f"approve_{task_id}"):
                                    db.approve_task(task_id)
                                    st.success("Task approved!")
                                    st.rerun()
                    
                    # Add new task
                    st.subheader("Add a New Task")
                    new_task_desc = st.text_input("Task Description", key=f"task_{goal_id}")
                    if st.button("Add Task", key=f"add_task_{goal_id}"):
                        if new_task_desc:
                            db.create_task(goal_id, new_task_desc)
                            st.success("Task submitted for manager approval!")
                            st.rerun()
                        else:
                            st.warning("Please enter a task description.")
                    
                    # Feedback on this goal
                    st.subheader("Feedback on this Goal")
                    feedback_items = db.read_feedback_for_goal(goal_id)
                    if feedback_items:
                        for f in feedback_items:
                            st.info(f"**Date:** {f[2].strftime('%Y-%m-%d %H:%M:%S')}\n\n**Feedback:** {f[1]}")
                    else:
                        st.info("No feedback for this goal yet.")
    
    # --- Performance History & Feedback ---
    elif selection == "Feedback & History":
        st.header("My Performance History")
        
        all_goals = db.read_goals(employee_id=user['id'])
        if all_goals:
            st.subheader("Goal History")
            # Convert goals to a DataFrame for cleaner display
            import pandas as pd
            goals_df = pd.DataFrame(all_goals, columns=["ID", "Description", "Due Date", "Status", "Employee ID"])
            goals_df = goals_df.drop(columns=["Employee ID"])
            st.dataframe(goals_df)

        st.subheader("Feedback History")
        all_feedback = db.read_all_feedback_for_employee(user['id'])
        if all_feedback:
            for f in all_feedback:
                st.info(f"**Goal:** {f[3]}\n**Date:** {f[2].strftime('%Y-%m-%d %H:%M:%S')}\n\n**Feedback:** {f[1]}")
        else:
            st.info("No feedback has been provided for you yet.")

    # --- Business Insights ---
    elif selection == "Business Insights":
        st.header("Business Insights & Metrics")
        insights = db.get_business_insights()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Goals", insights['total_goals'])
            st.metric("Goals In Progress", insights['goals_in_progress'])
        with col2:
            st.metric("Completed Goals", insights['completed_goals'])
        with col3:
            st.metric("Oldest Due Date", insights['oldest_due_date'])
            st.metric("Furthest Due Date", insights['furthest_due_date'])

        st.markdown("### Goal Status Distribution")
        # Creating a simple chart with SUM/COUNT
        goal_status_counts = {}
        for goal in db.read_goals():
            status = goal[3]
            goal_status_counts[status] = goal_status_counts.get(status, 0) + 1
        
        if goal_status_counts:
            import pandas as pd
            status_df = pd.DataFrame(list(goal_status_counts.items()), columns=['Status', 'Count'])
            st.bar_chart(status_df.set_index('Status'))

# --- Application Entry Point ---
if st.session_state.logged_in_user:
    main_app()
else:
    login_form()
    st.title("Performance Management System")
    st.markdown("Please log in using the sidebar to continue.")