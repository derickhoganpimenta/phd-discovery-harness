# This file is auto-generated from the current state of the database. Instead
# of editing this file, please use the migrations feature of Active Record to
# incrementally modify your database, and then regenerate this schema definition.
#
# This file is the source Rails uses to define your schema when running `bin/rails
# db:schema:load`. When creating a new database, `bin/rails db:schema:load` tends to
# be faster and is potentially less error prone than running all of your
# migrations from scratch. Old migrations may fail to apply correctly if those
# migrations use external dependencies or application code.
#
# It's strongly recommended that you check this file into your version control system.

ActiveRecord::Schema[8.1].define(version: 2025_08_22_000007) do
  # These are extensions that must be enabled in order to support this database
  enable_extension "pg_catalog.plpgsql"

  create_table "class_sessions", force: :cascade do |t|
    t.text "cancellation_reason"
    t.datetime "cancelled_at"
    t.integer "capacity", null: false
    t.datetime "created_at", null: false
    t.text "description"
    t.datetime "ends_at", null: false
    t.datetime "starts_at", null: false
    t.integer "status", default: 0, null: false
    t.string "title", null: false
    t.datetime "updated_at", null: false
  end

  create_table "enrollments", force: :cascade do |t|
    t.datetime "cancelled_at"
    t.bigint "class_session_id", null: false
    t.datetime "created_at", null: false
    t.datetime "enrolled_at", null: false
    t.bigint "member_id", null: false
    t.integer "status", default: 0, null: false
    t.datetime "updated_at", null: false
    t.index ["class_session_id"], name: "index_enrollments_on_class_session_id"
    t.index ["member_id", "class_session_id"], name: "index_enrollments_on_member_and_class_session_active", unique: true, where: "(status = 0)"
    t.index ["member_id"], name: "index_enrollments_on_member_id"
  end

  create_table "members", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.string "email", null: false
    t.string "first_name", null: false
    t.string "last_name", null: false
    t.string "phone"
    t.integer "status", default: 0, null: false
    t.datetime "updated_at", null: false
    t.bigint "user_id"
    t.index ["email"], name: "index_members_on_email", unique: true
    t.index ["user_id"], name: "index_members_on_user_id", unique: true, where: "(user_id IS NOT NULL)"
  end

  create_table "membership_plans", force: :cascade do |t|
    t.boolean "active", default: true, null: false
    t.datetime "created_at", null: false
    t.text "description"
    t.decimal "monthly_price", precision: 10, scale: 2, default: "0.0", null: false
    t.string "name", null: false
    t.datetime "updated_at", null: false
    t.index ["name"], name: "index_membership_plans_on_name", unique: true
  end

  create_table "memberships", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.date "ends_on"
    t.bigint "member_id", null: false
    t.bigint "membership_plan_id", null: false
    t.date "starts_on", null: false
    t.integer "status", default: 0, null: false
    t.datetime "suspended_at"
    t.text "suspension_reason"
    t.datetime "updated_at", null: false
    t.index ["member_id"], name: "index_memberships_on_member_id"
    t.index ["membership_plan_id"], name: "index_memberships_on_membership_plan_id"
  end

  create_table "notification_logs", force: :cascade do |t|
    t.text "body", null: false
    t.datetime "created_at", null: false
    t.bigint "member_id", null: false
    t.jsonb "metadata", default: {}, null: false
    t.string "notification_type", null: false
    t.integer "status", default: 0, null: false
    t.string "subject", null: false
    t.datetime "updated_at", null: false
    t.index ["member_id"], name: "index_notification_logs_on_member_id"
  end

  create_table "users", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.string "email", null: false
    t.string "name", null: false
    t.string "password_digest", null: false
    t.integer "role", default: 0, null: false
    t.datetime "updated_at", null: false
    t.index ["email"], name: "index_users_on_email", unique: true
  end

  add_foreign_key "enrollments", "class_sessions"
  add_foreign_key "enrollments", "members"
  add_foreign_key "members", "users"
  add_foreign_key "memberships", "members"
  add_foreign_key "memberships", "membership_plans"
  add_foreign_key "notification_logs", "members"
end
