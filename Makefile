.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara729 demo

grafico:
	./bin/ara729 grafico assets/grafico.svg

serve:
	./bin/ara729 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara729 grafico /tmp/ara729-grafico-check.svg
	diff assets/grafico.svg /tmp/ara729-grafico-check.svg
	./bin/ara729 demo > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
