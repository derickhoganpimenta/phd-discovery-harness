# frozen_string_literal: true

class DsrHarnessV2Schema < ActiveRecord::Migration[8.1]
  def change
    create_table :agent_settings do |t|
      t.references :user, null: false, foreign_key: true, index: { unique: true }
      t.integer :llm_provider, default: 0, null: false
      t.string :llm_model, default: "gpt-4o-mini", null: false
      t.text :llm_api_key
      t.string :llm_api_base
      t.integer :default_discovery_mode, default: 1, null: false
      t.integer :default_max_list_pages, default: 2, null: false
      t.integer :default_max_agent_steps, default: 30, null: false
      t.timestamps
    end

    change_table :target_systems, bulk: true do |t|
      t.integer :browser_channel, default: 0, null: false
      t.integer :discovery_mode
      t.boolean :llm_inference_enabled
      t.string :llm_model_override
      t.integer :max_list_pages_override
      t.text :target_forward_headers_json
      t.integer :ui_surface_hint, default: 0, null: false
    end
  end
end
