# frozen_string_literal: true

module Internal
  class TargetsController < ApplicationController
    skip_forgery_protection
    before_action :verify_internal_token

    def show
      target = TargetSystem.find_by!(slug: params[:slug])
      api = target.active_generated_api
      render json: {
        slug: target.slug,
        normalized_url: target.normalized_url,
        target_login_email: target.target_login_email,
        target_login_password: target.target_login_password,
        target_login_url: target.target_login_url,
        access_mode: target.access_mode,
        browser_channel: target.browser_channel,
        target_forward_headers_json: target.target_forward_headers_json,
        ui_surface_hint: target.ui_surface_hint,
        api_host_mode: target.api_host_mode,
        custom_api_host: target.custom_api_host,
        custom_api_path_prefix: target.custom_api_path_prefix,
        dns_verified_at: target.dns_verified_at,
        status: target.status,
        openapi_spec: api&.openapi_spec,
        runtime_manifest: api&.runtime_manifest
      }
    end

    def index
      targets = TargetSystem.ready.includes(:generated_apis).map do |t|
        { slug: t.slug, custom_api_host: t.custom_api_host, dns_verified_at: t.dns_verified_at }
      end
      render json: targets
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
