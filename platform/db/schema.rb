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

ActiveRecord::Schema[8.1].define(version: 2025_08_26_120000) do
  # These are extensions that must be enabled in order to support this database
  enable_extension "pg_catalog.plpgsql"

  create_table "agent_settings", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.integer "default_discovery_mode", default: 1, null: false
    t.integer "default_max_agent_steps", default: 30, null: false
    t.integer "default_max_list_pages", default: 2, null: false
    t.string "llm_api_base"
    t.text "llm_api_key"
    t.string "llm_model", default: "gpt-4o-mini", null: false
    t.integer "llm_provider", default: 0, null: false
    t.datetime "updated_at", null: false
    t.bigint "user_id", null: false
    t.index ["user_id"], name: "index_agent_settings_on_user_id", unique: true
  end

  create_table "api_keys", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.datetime "last_used_at"
    t.string "name", null: false
    t.datetime "revoked_at"
    t.bigint "target_system_id", null: false
    t.string "token_digest", null: false
    t.string "token_prefix", null: false
    t.datetime "updated_at", null: false
    t.bigint "user_id", null: false
    t.index ["target_system_id"], name: "index_api_keys_on_target_system_id"
    t.index ["token_digest"], name: "index_api_keys_on_token_digest", unique: true
    t.index ["user_id"], name: "index_api_keys_on_user_id"
  end

  create_table "discovery_access_reports", force: :cascade do |t|
    t.string "block_type", null: false
    t.datetime "created_at", null: false
    t.jsonb "detected_signals", default: {}, null: false
    t.bigint "discovery_run_id", null: false
    t.jsonb "evidence_refs", default: {}, null: false
    t.text "owner_message", null: false
    t.datetime "persisted_at", null: false
    t.text "remediation_steps", null: false
    t.bigint "target_system_id", null: false
    t.datetime "updated_at", null: false
    t.index ["discovery_run_id"], name: "index_discovery_access_reports_on_discovery_run_id"
    t.index ["target_system_id"], name: "index_discovery_access_reports_on_target_system_id"
  end

  create_table "discovery_run_logs", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.jsonb "details_json", default: {}, null: false
    t.bigint "discovery_run_id", null: false
    t.string "event_type", null: false
    t.integer "http_status"
    t.integer "level", default: 0, null: false
    t.text "message", null: false
    t.string "page_url"
    t.string "screenshot_ref"
    t.datetime "updated_at", null: false
    t.index ["discovery_run_id"], name: "index_discovery_run_logs_on_discovery_run_id"
  end

  create_table "discovery_runs", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.text "error_message"
    t.integer "exploration_level", default: 2, null: false
    t.integer "failure_category"
    t.datetime "finished_at"
    t.datetime "started_at"
    t.integer "status", default: 0, null: false
    t.bigint "target_system_id", null: false
    t.datetime "updated_at", null: false
    t.index ["target_system_id"], name: "index_discovery_runs_on_target_system_id"
  end

  create_table "evaluation_reports", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.bigint "discovery_run_id", null: false
    t.jsonb "metrics_json", default: {}, null: false
    t.text "summary"
    t.bigint "target_system_id", null: false
    t.datetime "updated_at", null: false
    t.index ["discovery_run_id"], name: "index_evaluation_reports_on_discovery_run_id"
    t.index ["target_system_id"], name: "index_evaluation_reports_on_target_system_id"
  end

  create_table "generated_apis", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.bigint "discovery_run_id", null: false
    t.jsonb "openapi_spec", default: {}, null: false
    t.datetime "published_at"
    t.jsonb "runtime_manifest", default: {}, null: false
    t.bigint "target_system_id", null: false
    t.datetime "updated_at", null: false
    t.index ["discovery_run_id"], name: "index_generated_apis_on_discovery_run_id"
    t.index ["target_system_id"], name: "index_generated_apis_on_target_system_id"
  end

  create_table "observations", force: :cascade do |t|
    t.jsonb "action_json", default: {}, null: false
    t.datetime "created_at", null: false
    t.bigint "discovery_run_id", null: false
    t.string "evidence_ref"
    t.string "page_url", null: false
    t.integer "sequence", null: false
    t.jsonb "state_json", default: {}, null: false
    t.datetime "updated_at", null: false
    t.index ["discovery_run_id", "sequence"], name: "index_observations_on_discovery_run_id_and_sequence", unique: true
    t.index ["discovery_run_id"], name: "index_observations_on_discovery_run_id"
  end

  create_table "operational_models", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.bigint "discovery_run_id", null: false
    t.jsonb "model_json", default: {}, null: false
    t.datetime "updated_at", null: false
    t.integer "version", default: 1, null: false
    t.index ["discovery_run_id"], name: "index_operational_models_on_discovery_run_id"
  end

  create_table "target_systems", force: :cascade do |t|
    t.integer "access_mode", default: 0, null: false
    t.boolean "allow_temp_record_probing", default: false, null: false
    t.integer "api_host_mode", default: 0, null: false
    t.integer "browser_channel", default: 0, null: false
    t.text "context_prompt"
    t.datetime "created_at", null: false
    t.string "custom_api_host"
    t.string "custom_api_path_prefix", default: "/{slug}"
    t.integer "discovery_mode"
    t.string "dns_verification_token"
    t.datetime "dns_verified_at"
    t.boolean "llm_inference_enabled"
    t.string "llm_model_override"
    t.integer "max_list_pages_override"
    t.string "name", null: false
    t.string "normalized_url", null: false
    t.bigint "owner_id", null: false
    t.boolean "require_platform_api_key", default: false, null: false
    t.string "slug", null: false
    t.integer "status", default: 0, null: false
    t.text "target_forward_headers_json"
    t.string "target_login_email"
    t.string "target_login_password"
    t.string "target_login_url"
    t.integer "ui_surface_hint", default: 0, null: false
    t.datetime "updated_at", null: false
    t.index ["normalized_url"], name: "index_target_systems_on_normalized_url", unique: true
    t.index ["owner_id"], name: "index_target_systems_on_owner_id"
    t.index ["slug"], name: "index_target_systems_on_slug", unique: true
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

  add_foreign_key "agent_settings", "users"
  add_foreign_key "api_keys", "target_systems"
  add_foreign_key "api_keys", "users"
  add_foreign_key "discovery_access_reports", "discovery_runs"
  add_foreign_key "discovery_access_reports", "target_systems"
  add_foreign_key "discovery_run_logs", "discovery_runs"
  add_foreign_key "discovery_runs", "target_systems"
  add_foreign_key "evaluation_reports", "discovery_runs"
  add_foreign_key "evaluation_reports", "target_systems"
  add_foreign_key "generated_apis", "discovery_runs"
  add_foreign_key "generated_apis", "target_systems"
  add_foreign_key "observations", "discovery_runs"
  add_foreign_key "operational_models", "discovery_runs"
  add_foreign_key "target_systems", "users", column: "owner_id"
end
