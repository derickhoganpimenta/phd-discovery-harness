namespace :harness do
  desc "Evaluate discovery against ground truth benchmark"
  task :evaluate, [ :slug ] => :environment do |_t, args|
    slug = args[:slug] || ENV["SLUG"]
    abort "Usage: bin/rails harness:evaluate[slug]" unless slug

    target = TargetSystem.find_by!(slug: slug)
    run = target.latest_discovery_run
    abort "No discovery run" unless run

    report = EvaluationService.run!(target_system: target, discovery_run: run)
    puts report.summary
    puts report.metrics_json.to_json
  end
end
