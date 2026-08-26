# frozen_string_literal: true

class BatchEvaluationService
  def self.run!(user:)
    results = []
    TargetSystem.owned_by(user).find_each do |target|
      run = target.latest_discovery_run
      next unless run&.completed? && run.operational_model

      report = EvaluationService.run!(target_system: target, discovery_run: run)
      results << { slug: target.slug, f1: report.metrics_json.dig("operations", "f1") }
    end
    results
  end
end
