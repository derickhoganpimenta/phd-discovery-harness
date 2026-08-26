# frozen_string_literal: true

class AgentSettingsForm
  include ActiveModel::Model
  include ActiveModel::Attributes

  attribute :llm_provider, :string, default: "openai"
  attribute :llm_model, :string, default: "gpt-4o-mini"
  attribute :llm_api_key, :string
  attribute :llm_api_base, :string
  attribute :default_discovery_mode, :string, default: "heuristic"
  attribute :default_max_list_pages, :integer, default: 2
  attribute :default_max_agent_steps, :integer, default: 30

  def self.from_record(record)
    return new if record.nil?

    new(
      llm_provider: record.llm_provider,
      llm_model: record.llm_model,
      llm_api_base: record.llm_api_base,
      default_discovery_mode: record.default_discovery_mode,
      default_max_list_pages: record.default_max_list_pages,
      default_max_agent_steps: record.default_max_agent_steps
    )
  end

  def apply_to(record)
    record.llm_provider = llm_provider
    record.llm_model = llm_model
    record.llm_api_base = llm_api_base
    record.default_discovery_mode = default_discovery_mode
    record.default_max_list_pages = default_max_list_pages
    record.default_max_agent_steps = default_max_agent_steps
    record.llm_api_key = llm_api_key if llm_api_key.present?
    record
  end
end
