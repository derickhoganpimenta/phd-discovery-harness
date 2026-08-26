# frozen_string_literal: true

class EvaluationReportsController < ApplicationController
  before_action :require_login
  before_action :set_target

  def index
    @reports = @target.evaluation_reports.includes(:discovery_run).order(created_at: :desc).limit(50)
  end

  def show
    @report = @target.evaluation_reports.find(params[:id])
  end

  def create
    run = @target.latest_discovery_run
    unless run&.completed? && run.operational_model
      redirect_to target_system_path(@target), alert: "No completed discovery run to evaluate."
      return
    end

    report = EvaluationService.run!(target_system: @target, discovery_run: run)
    redirect_to target_system_evaluation_report_path(@target, report), notice: "Evaluation completed."
  rescue StandardError => e
    redirect_to target_system_path(@target), alert: "Evaluation failed: #{e.message}"
  end

  private

  def set_target
    @target = TargetSystem.find_by!(slug: params[:target_system_slug])
    require_owner!(@target)
  end
end
