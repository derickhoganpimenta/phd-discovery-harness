# frozen_string_literal: true

class EvaluationsController < ApplicationController
  before_action :require_login

  def create
    BatchEvaluationService.run!(user: current_user)
    redirect_to dashboard_path, notice: "Batch evaluation completed for all ready targets."
  rescue StandardError => e
    redirect_to dashboard_path, alert: "Batch evaluation failed: #{e.message}"
  end
end
