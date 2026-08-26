# frozen_string_literal: true

module Internal
  class DiscoveryConfigsController < ApplicationController
    skip_forgery_protection
    before_action :verify_internal_token

    def show
      run = DiscoveryRun.includes(target_system: { owner: :agent_settings }).find(params[:id])
      target = run.target_system
      settings = target.owner.agent_settings

      render json: {
        discovery_run_id: run.id,
        slug: target.slug,
        browser_channel: target.browser_channel,
        discovery_mode: target.discovery_mode || settings&.default_discovery_mode,
        llm_inference_enabled: target.llm_inference_enabled.nil? ? settings&.llm_configured? : target.llm_inference_enabled,
        llm_model_override: target.llm_model_override,
        max_list_pages_override: target.max_list_pages_override,
        ui_surface_hint: target.ui_surface_hint,
        target_login_email: target.target_login_email,
        target_login_password: target.target_login_password,
        target_login_url: target.target_login_url,
        target_forward_headers_json: target.target_forward_headers_json,
        agent_llm_provider: settings&.llm_provider,
        agent_llm_model: settings&.llm_model,
        agent_llm_api_key: settings&.llm_api_key,
        agent_llm_api_base: settings&.llm_api_base,
        agent_default_discovery_mode: settings&.default_discovery_mode,
        agent_default_max_list_pages: settings&.default_max_list_pages,
        agent_default_max_agent_steps: settings&.default_max_agent_steps
      }
    end

    private

    def verify_internal_token
      token = request.headers["X-Internal-Token"]
      head :unauthorized unless ActiveSupport::SecurityUtils.secure_compare(
        token.to_s, ENV.fetch("INTERNAL_API_TOKEN", "dev-internal-token")
      )
    end
  end
end
