# frozen_string_literal: true

class CreateHarnessSchema < ActiveRecord::Migration[8.1]
  def change
    create_table :users do |t|
      t.string :email, null: false
      t.string :password_digest, null: false
      t.string :name, null: false
      t.integer :role, null: false, default: 0
      t.timestamps
    end
    add_index :users, :email, unique: true

    create_table :target_systems do |t|
      t.string :slug, null: false
      t.string :normalized_url, null: false
      t.string :name, null: false
      t.references :owner, null: false, foreign_key: { to_table: :users }
      t.string :target_login_email, null: false
      t.string :target_login_password, null: false
      t.text :context_prompt
      t.integer :access_mode, null: false, default: 0
      t.boolean :require_platform_api_key, null: false, default: false
      t.integer :api_host_mode, null: false, default: 0
      t.string :custom_api_host
      t.string :custom_api_path_prefix, default: "/{slug}"
      t.string :dns_verification_token
      t.datetime :dns_verified_at
      t.integer :status, null: false, default: 0
      t.timestamps
    end
    add_index :target_systems, :slug, unique: true
    add_index :target_systems, :normalized_url, unique: true

    create_table :discovery_runs do |t|
      t.references :target_system, null: false, foreign_key: true
      t.integer :status, null: false, default: 0
      t.datetime :started_at
      t.datetime :finished_at
      t.integer :failure_category
      t.text :error_message
      t.integer :exploration_level, null: false, default: 2
      t.timestamps
    end

    create_table :discovery_run_logs do |t|
      t.references :discovery_run, null: false, foreign_key: true
      t.integer :level, null: false, default: 0
      t.string :event_type, null: false
      t.text :message, null: false
      t.jsonb :details_json, null: false, default: {}
      t.string :screenshot_ref
      t.string :page_url
      t.integer :http_status
      t.timestamps
    end

    create_table :discovery_access_reports do |t|
      t.references :discovery_run, null: false, foreign_key: true
      t.references :target_system, null: false, foreign_key: true
      t.string :block_type, null: false
      t.jsonb :detected_signals, null: false, default: {}
      t.jsonb :evidence_refs, null: false, default: {}
      t.text :remediation_steps, null: false
      t.text :owner_message, null: false
      t.datetime :persisted_at, null: false
      t.timestamps
    end

    create_table :observations do |t|
      t.references :discovery_run, null: false, foreign_key: true
      t.integer :sequence, null: false
      t.string :page_url, null: false
      t.jsonb :action_json, null: false, default: {}
      t.jsonb :state_json, null: false, default: {}
      t.string :evidence_ref
      t.timestamps
    end
    add_index :observations, [ :discovery_run_id, :sequence ], unique: true

    create_table :operational_models do |t|
      t.references :discovery_run, null: false, foreign_key: true
      t.jsonb :model_json, null: false, default: {}
      t.integer :version, null: false, default: 1
      t.timestamps
    end

    create_table :generated_apis do |t|
      t.references :target_system, null: false, foreign_key: true
      t.references :discovery_run, null: false, foreign_key: true
      t.jsonb :openapi_spec, null: false, default: {}
      t.jsonb :runtime_manifest, null: false, default: {}
      t.datetime :published_at
      t.timestamps
    end

    create_table :api_keys do |t|
      t.references :user, null: false, foreign_key: true
      t.references :target_system, null: false, foreign_key: true
      t.string :name, null: false
      t.string :token_digest, null: false
      t.string :token_prefix, null: false
      t.datetime :last_used_at
      t.datetime :revoked_at
      t.timestamps
    end
    add_index :api_keys, :token_digest, unique: true

    create_table :evaluation_reports do |t|
      t.references :target_system, null: false, foreign_key: true
      t.references :discovery_run, null: false, foreign_key: true
      t.jsonb :metrics_json, null: false, default: {}
      t.text :summary
      t.timestamps
    end
  end
end
