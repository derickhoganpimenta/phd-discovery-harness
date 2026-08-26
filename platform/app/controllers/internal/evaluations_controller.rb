# frozen_string_literal: true

module Internal
  class EvaluationsController < ApplicationController
    skip_forgery_protection
    before_action :verify_internal_token

    def create
      target = TargetSystem.find_by!(slug: params[:slug])
      run = target.latest_discovery_run
      return render json: { error: "No discovery run" }, status: :unprocessable_entity unless run

      report = EvaluationService.run!(target_system: target, discovery_run: run)
      render json: { id: report.id, summary: report.summary, metrics: report.metrics_json }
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
