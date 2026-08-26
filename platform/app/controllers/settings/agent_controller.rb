# frozen_string_literal: true

module Settings
  class AgentController < ApplicationController
    before_action :require_login

    def show
      @settings = current_user.agent_settings || current_user.create_agent_settings!
      @form = AgentSettingsForm.from_record(@settings)
    end

    def update
      @settings = current_user.agent_settings || current_user.create_agent_settings!
      @form = AgentSettingsForm.new(agent_settings_params)
      @form.apply_to(@settings)

      if @settings.save
        redirect_to settings_agent_path, notice: "Agent settings updated."
      else
        render :show, status: :unprocessable_entity
      end
    end

    def test_llm
      @settings = current_user.agent_settings
      unless @settings&.llm_configured?
        redirect_to settings_agent_path, alert: "Configure an API key first."
        return
      end

      result = LlmConnectionTester.test(@settings)
      if result[:ok]
        redirect_to settings_agent_path, notice: "LLM connection successful (#{result[:model]})."
      else
        redirect_to settings_agent_path, alert: "LLM connection failed: #{result[:error]}"
      end
    end

    private

    def agent_settings_params
      params.require(:agent_settings_form).permit(
        :llm_provider, :llm_model, :llm_api_key, :llm_api_base,
        :default_discovery_mode, :default_max_list_pages, :default_max_agent_steps
      )
    end
  end
end
