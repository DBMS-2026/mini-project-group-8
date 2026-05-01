import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from sqlalchemy import create_engine
from database import Base, DATABASE_URL
from models import *  # This imports all models so Base.metadata.create_all works

# We first connect to the default 'postgres' database to create 'smartspend' if it doesn't exist
def create_database():
    try:
        # Connect to default database
        conn = psycopg2.connect(
            user="postgres",
            password="9492",
            host="localhost",
            port="5432",
            database="postgres"
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        # Check if database exists
        cur.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = 'smartspend'")
        exists = cur.fetchone()
        
        if not exists:
            cur.execute("CREATE DATABASE smartspend")
            print("Database 'smartspend' created successfully.")
        else:
            print("Database 'smartspend' already exists.")
            
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error creating database: {e}")

def create_triggers_and_functions():
    engine = create_engine(DATABASE_URL)
    
    # 1. Create the tables
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    
    # 2. Add raw SQL for triggers and functions (Database Logic Role)
    print("Creating triggers and functions...")
    with engine.connect() as conn:
        # Function to check budget
        function_sql = """
        CREATE OR REPLACE FUNCTION check_budget_limit()
        RETURNS TRIGGER AS $$
        DECLARE
            v_monthly_limit FLOAT;
            v_total_spent FLOAT;
            v_current_month DATE;
            v_category_name VARCHAR;
            v_budget_record RECORD;
            v_budget_spent FLOAT;
        BEGIN
            -- 1. Check Category-level Limit
            SELECT monthly_budget_limit, name INTO v_monthly_limit, v_category_name
            FROM categories
            WHERE id = NEW.category_id;
            
            v_current_month := date_trunc('month', NEW.transaction_date)::DATE;

            IF v_monthly_limit IS NOT NULL AND v_monthly_limit > 0 THEN
                SELECT COALESCE(SUM(amount), 0) INTO v_total_spent
                FROM transactions
                WHERE category_id = NEW.category_id
                AND date_trunc('month', transaction_date)::DATE = v_current_month;

                IF v_total_spent > v_monthly_limit AND (v_total_spent - NEW.amount) <= v_monthly_limit THEN
                    INSERT INTO alerts (user_id, type, priority, message, link, is_read, created_at)
                    VALUES (NEW.user_id, 'BUDGET', 'CRITICAL', 
                        'Category Limit Exceeded! You spent ₹' || v_total_spent || ' on ' || v_category_name || ' (Limit: ₹' || v_monthly_limit || ')',
                        '/budgets', FALSE, CURRENT_TIMESTAMP);
                ELSIF v_total_spent > (v_monthly_limit * 0.8) AND (v_total_spent - NEW.amount) <= (v_monthly_limit * 0.8) THEN
                    INSERT INTO alerts (user_id, type, priority, message, link, is_read, created_at)
                    VALUES (NEW.user_id, 'BUDGET', 'WARNING', 
                        'Category Budget Alert: ' || ROUND((v_total_spent/v_monthly_limit * 100)::numeric, 1) || '% used for ' || v_category_name,
                        '/budgets', FALSE, CURRENT_TIMESTAMP);
                END IF;
            END IF;

            -- 2. Check Budget-level Limit (Multiple categories)
            FOR v_budget_record IN 
                SELECT b.id, b.name, b.amount 
                FROM budgets b
                JOIN budget_categories bc ON b.id = bc.budget_id
                WHERE bc.category_id = NEW.category_id
            LOOP
                -- Calculate total spent for ALL categories in this budget
                SELECT COALESCE(SUM(t.amount), 0) INTO v_budget_spent
                FROM transactions t
                JOIN budget_categories bc ON t.category_id = bc.category_id
                WHERE bc.budget_id = v_budget_record.id
                AND date_trunc('month', t.transaction_date)::DATE = v_current_month;

                IF v_budget_spent > v_budget_record.amount AND (v_budget_spent - NEW.amount) <= v_budget_record.amount THEN
                    INSERT INTO alerts (user_id, type, priority, message, link, is_read, created_at)
                    VALUES (NEW.user_id, 'BUDGET', 'CRITICAL', 
                        'Budget Overflow! "' || v_budget_record.name || '" limit reached. Spent: ₹' || v_budget_spent || ' (Limit: ₹' || v_budget_record.amount || ')',
                        '/budgets', FALSE, CURRENT_TIMESTAMP);
                ELSIF v_budget_spent > (v_budget_record.amount * 0.8) AND (v_budget_spent - NEW.amount) <= (v_budget_record.amount * 0.8) THEN
                    INSERT INTO alerts (user_id, type, priority, message, link, is_read, created_at)
                    VALUES (NEW.user_id, 'BUDGET', 'WARNING', 
                        'Budget Alert: "' || v_budget_record.name || '" is at ' || ROUND((v_budget_spent/v_budget_record.amount * 100)::numeric, 1) || '%',
                        '/budgets', FALSE, CURRENT_TIMESTAMP);
                END IF;
            END LOOP;
            
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
        
        # Trigger on transactions table
        trigger_sql = """
        DROP TRIGGER IF EXISTS trg_check_budget ON transactions;
        
        CREATE TRIGGER trg_check_budget
        AFTER INSERT OR UPDATE ON transactions
        FOR EACH ROW
        EXECUTE FUNCTION check_budget_limit();
        """
        
        # User health score update function (Gamification)
        health_score_function = """
        CREATE OR REPLACE FUNCTION update_health_score()
        RETURNS TRIGGER AS $$
        DECLARE
            v_type VARCHAR;
            v_current_score INTEGER;
        BEGIN
            -- Get the transaction type
            SELECT transaction_type INTO v_type
            FROM categories
            WHERE id = NEW.category_id;
            
            -- Get current health score
            SELECT health_score INTO v_current_score
            FROM users
            WHERE id = NEW.user_id;
            
            -- Adjust score
            IF v_type = 'INCOME' THEN
                v_current_score := v_current_score + 10;
            ELSIF v_type = 'EXPENSE' THEN
                v_current_score := v_current_score - 2;
            END IF;
            
            -- Cap score between 0 and 1000
            IF v_current_score > 1000 THEN
                v_current_score := 1000;
            ELSIF v_current_score < 0 THEN
                v_current_score := 0;
            END IF;
            
            -- Check if score fell below level (500)
            -- We alert if the NEW score is < 500 AND (either it just crossed OR there hasn't been an alert for this user in the last hour)
            IF v_current_score < 500 THEN
                IF NOT EXISTS (
                    SELECT 1 FROM alerts 
                    WHERE user_id = NEW.user_id 
                    AND type = 'HEALTH' 
                    AND created_at > (CURRENT_TIMESTAMP - INTERVAL '1 hour')
                ) THEN
                    INSERT INTO alerts (user_id, type, priority, message, link, is_read, created_at)
                    VALUES (
                        NEW.user_id, 
                        'HEALTH',
                        'WARNING',
                        'Financial Health Alert! Your score is currently ' || (v_current_score/100.0)::numeric(3,1) || '. Consider reviewing your recent expenses.',
                        '/dashboard',
                        FALSE,
                        CURRENT_TIMESTAMP
                    );
                END IF;
            END IF;

            -- Update user
            UPDATE users SET health_score = v_current_score WHERE id = NEW.user_id;
            
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
        
        health_score_trigger = """
        DROP TRIGGER IF EXISTS trg_update_health ON transactions;
        
        CREATE TRIGGER trg_update_health
        AFTER INSERT ON transactions
        FOR EACH ROW
        EXECUTE FUNCTION update_health_score();
        """

        # Group expense split trigger
        group_alert_function = """
        CREATE OR REPLACE FUNCTION notify_group_split()
        RETURNS TRIGGER AS $$
        DECLARE
            v_payer_name VARCHAR;
            v_expense_desc VARCHAR;
            v_group_id INTEGER;
        BEGIN
            -- Get payer name and expense description
            SELECT u.username, ge.description, ge.group_id INTO v_payer_name, v_expense_desc, v_group_id
            FROM users u, group_expenses ge
            WHERE u.id = ge.paid_by AND ge.id = NEW.expense_id;

            -- Only notify if the person owing is NOT the payer
            IF NEW.user_id != (SELECT paid_by FROM group_expenses WHERE id = NEW.expense_id) THEN
                INSERT INTO alerts (user_id, type, priority, message, link, is_read, created_at)
                VALUES (
                    NEW.user_id, 
                    'GROUP',
                    'INFO',
                    'New Debt: You owe ' || v_payer_name || ' ₹' || NEW.amount || ' for "' || v_expense_desc || '"',
                    '/groups',
                    FALSE,
                    CURRENT_TIMESTAMP
                );
            END IF;
            
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """

        group_alert_trigger = """
        DROP TRIGGER IF EXISTS trg_group_split ON group_expense_splits;
        
        CREATE TRIGGER trg_group_split
        AFTER INSERT ON group_expense_splits
        FOR EACH ROW
        EXECUTE FUNCTION notify_group_split();
        """
        
        from sqlalchemy import text
        conn.execute(text(function_sql))
        conn.execute(text(trigger_sql))
        conn.execute(text(health_score_function))
        conn.execute(text(health_score_trigger))
        conn.execute(text(group_alert_function))
        conn.execute(text(group_alert_trigger))
        conn.commit()
        print("Triggers and functions created successfully.")

if __name__ == "__main__":
    create_database()
    create_triggers_and_functions()
