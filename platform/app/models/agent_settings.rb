# frozen_string_literal: true

class AgentSettings < ApplicationRecord
  belongs_to :user

  encrypts :llm_api_key

  enum :llm_provider, { openai: 0, anthropic: 1, deepseek: 2, openrouter: 3, custom: 4 }, prefix: true
  enum :default_discovery_mode, { scripted: 0, heuristic: 1, llm: 2, agent: 3 }, prefix: true

  validates :llm_model, presence: true
  validates :default_max_list_pages, numericality: { greater_than: 0, less_than_or_equal_to: 10 }
  validates :default_max_agent_steps, numericality: { greater_than: 0, less_than_or_equal_to: 200 }

  def llm_configured?
    llm_api_key.present?
  end
end
